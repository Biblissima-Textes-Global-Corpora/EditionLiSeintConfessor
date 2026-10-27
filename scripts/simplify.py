"""Apply (with Saxon) XSL/simplify-for-dapytains.xsl to data/*.xml and write the result to an output directory.

Usage: python scripts/simplify.py [--layer reg|orig] [--out DIR] [--validate]
"""
import argparse
from pathlib import Path

from lxml import etree
from saxonche import PySaxonProcessor

ROOT = Path(__file__).resolve().parent.parent
RNG = ROOT.parent / "dapytains-sc" / "schema" / "cllg-tei.rng"

ap = argparse.ArgumentParser()
ap.add_argument("--layer", default="reg", choices=["reg", "orig"])
ap.add_argument("--out", default=str(ROOT / "simplified"))
ap.add_argument("--validate", action="store_true")
args = ap.parse_args()

proc = PySaxonProcessor(license=False)
xslt = proc.new_xslt30_processor().compile_stylesheet(stylesheet_file=str(ROOT / "XSL" / "simplify-for-dapytains.xsl"))
xslt.set_parameter("layer", proc.make_string_value(args.layer))
rng = etree.RelaxNG(etree.parse(str(RNG))) if args.validate else None
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
for f in sorted((ROOT / "data").glob("jns915.*.xml")):
    xml = xslt.transform_to_string(source_file=str(f))
    (out / f.name).write_text(xml, encoding="utf-8")
    res = etree.fromstring(xml.encode("utf-8"))
    msg = ""
    if rng:
        ok = rng.validate(res)
        msg = "valid" if ok else f"{len(rng.error_log)} errors"
        for e in list(rng.error_log)[:6]:
            msg += f"\n    l.{e.line} {e.message[:140]}"
    print(f.name, msg)
