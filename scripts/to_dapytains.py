"""Convert data/*.xml to Dapytains-compatible TEI and generate data/metadata.xml.

- expands the entities of entity-Wauchier.dtd and drops the DOCTYPE
- replaces refsDecl/cRefPattern by refsDecl/citeStructure (default tree: chapter.section)
- writes data/metadata.xml (DTS catalog)

Usage: python scripts/to_dapytains.py [FILES...]   (default: data/jns915.*.xml)
"""
import re
import sys
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DTD = ROOT / "entity-Wauchier.dtd"
TEI = "http://www.tei-c.org/ns/1.0"
NS = {"t": TEI}
YEAR = 2024
RNG = "../ODD/out/ODD_wauchier.rng"

REFSDECL = f"""<encodingDesc xmlns="{TEI}">
   <refsDecl n="default">
    <citeStructure unit="chapter" match="/TEI/text/body/div[@type='chapter']" use="@n">
     <citeStructure unit="section" match="div[@type='section']" use="@n" delim="."/>
    </citeStructure>
   </refsDecl>
  </encodingDesc>"""


def convert(path: Path) -> etree._Element:
    raw = path.read_bytes().decode("utf-8-sig")
    raw = re.sub(r'<!DOCTYPE TEI SYSTEM "[^"]*">', f'<!DOCTYPE TEI SYSTEM "{DTD}">', raw)
    parser = etree.XMLParser(load_dtd=True, resolve_entities=True, no_network=True)
    root = etree.fromstring(raw.encode("utf-8"), parser).getroottree().getroot()
    enc = root.find("t:teiHeader/t:encodingDesc", NS)
    old = enc.find("t:refsDecl", NS)
    new = etree.fromstring(REFSDECL).findall("t:refsDecl", NS)
    idx = enc.index(old)
    enc.remove(old)
    for i, r in enumerate(new):
        r.tail = old.tail
        enc.insert(idx + i, r)
    return root


def write(path: Path, root) -> None:
    body = etree.tostring(root, encoding="unicode")
    out = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<?xml-model href="{RNG}" type="application/xml" schematypens="http://relaxng.org/ns/structure/1.0"?>\n'
        f'<?xml-model href="{RNG}" type="application/xml" schematypens="http://purl.oclc.org/dsdl/schematron"?>\n'
        + body + "\n"
    )
    path.write_text(out, encoding="utf-8")


def metadata(files) -> str:
    cols = []
    for f in files:
        t = etree.parse(str(f)).getroot()
        title = " ".join(t.findtext("t:teiHeader/t:fileDesc/t:titleStmt/t:title", namespaces=NS).split())
        author = t.findtext("t:teiHeader/t:fileDesc/t:titleStmt/t:author", namespaces=NS).strip()
        name = f.name.removesuffix(".xml")           # jns915.jns1742.ciham-fro1
        work = ".".join(name.split(".")[:2])          # jns915.jns1742
        cols.append(f"""        <collection identifier="urn:cts:froLit:{work}">
            <title>{title}</title>
            <dublinCore>
                <creator xmlns="http://purl.org/dc/terms/">{author}</creator>
            </dublinCore>
            <members>
                <resource identifier="urn:cts:froLit:{name}" filepath="./{f.name}">
                    <title>{title}</title>
                    <description>{author} ({YEAR}). {title}. In Li Seint Confessor : édition critique, éd. Ariane Pinche. Paris : Honoré Champion.</description>
                </resource>
            </members>
        </collection>""")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<collection identifier="urn:cts:froLit:jns915">\n'
            '    <title>Wauchier de Denain, Vies de saints (Li Seint Confessor)</title>\n'
            '    <members>\n' + "\n".join(cols) + '\n    </members>\n</collection>\n')


if __name__ == "__main__":
    files = [Path(a) for a in sys.argv[1:]] or sorted(DATA.glob("jns915.*.xml"))
    for f in files:
        write(f, convert(f))
        print("converted", f.name)
    (DATA / "metadata.xml").write_text(metadata(files), encoding="utf-8")
    (ROOT / "wauchier.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<collection identifier="li-seint-confessor">\n'
        '    <title>Li Seint Confessor</title>\n    <members>\n'
        '        <collection filepath="data/metadata.xml"/>\n    </members>\n</collection>\n', encoding="utf-8")
