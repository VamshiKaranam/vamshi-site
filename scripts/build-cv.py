#!/usr/bin/env python3
"""Build static/cv.pdf from cv/CV_Karanam_UALR.docx.

Usage (from the repo root):  python3 scripts/build-cv.py

Needs LibreOffice (soffice). The Word file is not changed. A temporary copy
is adjusted so LibreOffice spaces bullet lists the way Word does: Word drops
the "auto" spacing between items of the same list, LibreOffice does not.
"""
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "cv" / "CV_Karanam_UALR.docx"
OUT = ROOT / "static" / "cv.pdf"


def tighten_lists(xml: str) -> str:
    paras = re.split(r"(?=<w:p[ >])", xml)

    def num_id(p):
        m = re.search(r'<w:numId w:val="(\d+)"/>', p)
        return m.group(1) if m else None

    for i, p in enumerate(paras[:-1]):
        nid = num_id(p)
        if not nid or num_id(paras[i + 1]) != nid:
            continue
        # Next paragraph is in the same list: no space after this one.
        m = re.search(r"<w:spacing\b[^>]*/>", p)
        if m:
            tag = m.group(0)
            tag = re.sub(r'\s+w:after(Autospacing)?="[^"]*"', "", tag)
            tag = tag.replace("<w:spacing", '<w:spacing w:after="0" w:afterAutospacing="0"', 1)
            p = p[: m.start()] + tag + p[m.end():]
        else:
            p = p.replace("<w:pPr>", '<w:pPr><w:spacing w:after="0" w:afterAutospacing="0"/>', 1)
        paras[i] = p
        # And no space before the next one.
        q = paras[i + 1]
        m = re.search(r"<w:spacing\b[^>]*/>", q)
        if m:
            tag = re.sub(r'\s+w:before(Autospacing)?="[^"]*"', "", m.group(0))
            tag = tag.replace("<w:spacing", '<w:spacing w:before="0" w:beforeAutospacing="0"', 1)
            paras[i + 1] = q[: m.start()] + tag + q[m.end():]
    return "".join(paras)


def main():
    if not SRC.exists():
        sys.exit(f"Missing {SRC}")
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        sys.exit("LibreOffice (soffice) is needed to build the PDF.")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        work = tmp / "cv.docx"
        with zipfile.ZipFile(SRC) as zin, zipfile.ZipFile(work, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "word/document.xml":
                    data = tighten_lists(data.decode("utf-8")).encode("utf-8")
                zout.writestr(item, data)
        subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(tmp), str(work)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        shutil.copyfile(tmp / "cv.pdf", OUT)
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
