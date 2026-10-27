"""Local reading environment: renders simplified/*.xml with dapytains-sc's tei-to-html.xsl + site.css.

Usage: python scripts/build_reader.py   then open reader/index.html
Needs: python scripts/simplify.py first, run with the dapytains-sc Python (saxonche, lxml).
"""
import argparse
import html
import shutil
from pathlib import Path

from lxml import etree
from saxonche import PySaxonProcessor

ROOT = Path(__file__).resolve().parent.parent
DSC = ROOT.parent / "dapytains-sc"
NS = {"t": "http://www.tei-c.org/ns/1.0"}

READER_JS = """<script>
// margin notes: align each one with its mark and stack them so that none overlaps the previous one.
// site.css makes paragraphs position:relative, so top/left are measured from each note's offsetParent.
const stack = () => {
  const root = document.querySelector('.tei-text'), wide = matchMedia('(min-width: 1200px)').matches;
  const rr = root.getBoundingClientRect();
  let floor = -Infinity;                      // viewport-independent: distance from the top of root
  for (const n of root.querySelectorAll('.tei-note')) {
    const b = n.querySelector('.tei-note-body');
    b.style.top = b.style.left = '';
    if (!wide) continue;
    const op = b.offsetParent.getBoundingClientRect();
    const t = Math.max(n.getBoundingClientRect().top - rr.top, floor);
    b.style.top = (rr.top + t - op.top) + 'px';
    b.style.left = (rr.right + 24 - op.left) + 'px';
    floor = t + b.offsetHeight + 8;
  }
};
addEventListener('load', stack); addEventListener('resize', stack);
document.fonts.ready.then(stack);
// the text reflows when fonts load: measure again whenever its height changes
new ResizeObserver(() => requestAnimationFrame(stack)).observe(document.querySelector('.tei-text'));
for (const n of document.querySelectorAll('.tei-note')) {
  for (const ev of ['mouseenter', 'mouseleave']) n.addEventListener(ev, () => n.classList.toggle('on', ev === 'mouseenter'));
}
const root = document.querySelector('.tei-text');
// one source of truth: the checkbox. Applied at load too, since browsers may restore a previous state.
const options = [['opt-sigla', 'no-sigla'], ['opt-pages', 'hide-pages']];
const apply = () => {
  for (const [id, cls] of options) root.classList.toggle(cls, !document.getElementById(id).checked);
  stack();
};
for (const [id] of options) document.getElementById(id).addEventListener('change', apply);
addEventListener('pageshow', apply);   // also on back/forward navigation
</script>"""

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=str(ROOT / "reader"))
args = ap.parse_args()

out = Path(args.out)
(out / "t").mkdir(parents=True, exist_ok=True)
shutil.copy(DSC / "xslt" / "site.css", out / "site.css")
(out / "reader.css").write_text(
    ".hide-pages .tei-pb, .hide-pages .tei-cb, .hide-pages .tei-lb { display: none; }\n"
    ".witnesses { margin: 0; padding-left: 1.2rem; }\n"
    ".toc { font-family: var(--sans); font-size: .85rem; margin: 0 0 18px; }\n"
    ".toc ol { columns: 3 8rem; margin: 6px 0 0; padding-left: 1.4rem; }\n"
    # notes in the right margin on wide screens (site.css keeps its hover popup on narrow ones)
    "@media (min-width: 1200px) {\n"
    "  .tei-text { position: relative; margin-left: max(24px, calc((100vw - 58rem) / 2)); margin-right: 0; }\n"
    "  .tei-note { position: static; cursor: default; }\n"
    "  .tei-note-body { display: block; position: absolute; left: calc(100% + 1.5rem); width: 16rem; z-index: 1;\n"
    "    background: none; border: 0; border-left: 2px solid var(--line); border-radius: 0; box-shadow: none;\n"
    "    padding: 0 0 0 10px; font: .8rem/1.45 var(--sans); color: var(--muted); }\n"
    "  .tei-note-mark { cursor: pointer; }\n"
    "  .tei-note.on .tei-note-body { border-left-color: var(--accent); color: inherit; }\n"
    "  .tei-note.on .tei-note-mark { background: color-mix(in srgb, var(--accent) 20%, transparent); }\n"
    "}\n", encoding="utf-8")

proc = PySaxonProcessor(license=False)
xslt = proc.new_xslt30_processor().compile_stylesheet(stylesheet_file=str(DSC / "xslt" / "tei-to-html.xsl"))


def page(title, body):
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{html.escape(title)}</title><link rel="stylesheet" href="{{root}}site.css">'
            f'<link rel="stylesheet" href="{{root}}reader.css"></head><body>{body}</body></html>')


def txt(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def provenance(tei):
    """Who is behind the text, read from the teiHeader only (same rows as dapytains-sc)."""
    x = lambda q: tei.xpath(q, namespaces=NS)
    rows = []
    src = x("//t:sourceDesc/t:bibl[not(@xml:id)]")
    if src:
        b = src[0]
        rows.append(("Source", html.escape(txt(b))))
    eds = [txt(e) for e in x("//t:titleStmt/t:editor")]
    if eds:
        rows.append(("Editor", html.escape("; ".join(eds))))
    pub = x("//t:publicationStmt")
    if pub:
        enc = ", ".join(v for v in (txt(pub[0].find("t:publisher", NS)), txt(pub[0].find("t:date", NS))) if v)
        if enc:
            rows.append(("TEI encoding", html.escape(enc)))
    wits = x("//t:sourceDesc/t:bibl[@xml:id]")
    if wits:
        li = "".join(f"<li><b>{html.escape(w.get('{http://www.w3.org/XML/1998/namespace}id'))}</b> {html.escape(txt(w))}</li>" for w in wits)
        rows.append(("Witnesses", f'<ul class="witnesses">{li}</ul>'))
    langs = [txt(l) for l in x("//t:langUsage/t:language")]
    if langs:
        rows.append(("Language", html.escape("; ".join(langs))))
    for lic in x("//t:publicationStmt//t:licence"):
        href = lic.get("target")
        rows.append(("Licence", f'<a href="{html.escape(href)}">{html.escape(txt(lic))}</a>' if href else html.escape(txt(lic))))
    for ch in x("//t:revisionDesc/t:change"):
        rows.append(("Revision", html.escape((ch.get("when") + " — " if ch.get("when") else "") + txt(ch))))
    if not rows:
        return ""
    dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
    return f'<details class="provenance" open><summary>Edition and TEI encoding</summary><dl>{dl}</dl></details>'


works = []
for f in sorted((ROOT / "simplified").glob("jns915.*.xml")):
    tei = etree.parse(str(f)).getroot()
    title = " ".join(tei.findtext("t:teiHeader/t:fileDesc/t:titleStmt/t:title", namespaces=NS).split())
    text = tei.find("t:text", NS)
    shell = etree.Element("{%s}TEI" % NS["t"], nsmap={None: NS["t"]})
    shell.append(text)
    rendered = xslt.transform_to_string(xdm_node=proc.parse_xml(xml_text=etree.tostring(shell, encoding="unicode")))
    stem = f.name.removesuffix(".xml")
    chapters = [(c.get("n"), " ".join("".join(c.xpath("t:head[1]//text()", namespaces=NS)).split()))
                for c in text.xpath("t:body/t:div[@type='chapter']", namespaces=NS)]
    toc = "".join(f'<li><a href="#n-{html.escape(n)}">{html.escape(n)}{" · " + html.escape(h[:50]) if h else ""}</a></li>'
                  for n, h in chapters)
    bar = (f'<div class="reader-bar"><span class="grow"><a href="../index.html">Li Seint Confessor</a> › {html.escape(title)}</span>'
           '<label><input type="checkbox" id="opt-sigla" checked autocomplete="off"> editorial signs</label>'
           '<label><input type="checkbox" id="opt-pages" autocomplete="off"> page marks</label></div>')
    body = (f'{bar}<div class="tei-text" lang="fro"><h1>{html.escape(title)}</h1>'
            f'{provenance(tei)}<details class="toc"><summary>{len(chapters)} chapters</summary><ol>{toc}</ol></details>{rendered}</div>{READER_JS}')
    (out / "t" / f"{stem}.html").write_text(page(title, body).replace("{root}", "../"), encoding="utf-8")
    works.append((stem, title))
    print("wrote", stem)

rows = "".join(f'<tr><td><a href="t/{s}.html">{html.escape(t)}</a></td><td class="muted">{s.split(".")[1]}</td></tr>'
               for s, t in works)
(out / "index.html").write_text(page("Li Seint Confessor", (
    '<main><h1>Li Seint Confessor</h1><p class="muted">Wauchier de Denain, éd. Ariane Pinche (Honoré Champion, 2024). '
    f'Simplified TEI, rendered with the dapytains-sc stylesheet.</p><table>{rows}</table></main>')).replace("{root}", ""),
    encoding="utf-8")
