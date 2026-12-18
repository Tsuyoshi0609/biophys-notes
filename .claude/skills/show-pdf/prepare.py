#!/usr/bin/env python3
"""Prepare a PDF for publishing as an Artifact viewer.

usage: prepare.py <pdf path> <work root>

Writes <work root>/show-pdf/<name>-<hash>/index.html (the viewer, titled
after the PDF) and doc.pdf (a copy of the PDF) next to it. The same PDF path
always maps to the same folder, so republishing it keeps one artifact.
A PDF over the Artifact limit is shrunk with Ghostscript (images downsampled,
/printer -> /ebook -> /screen) until it fits; the source PDF is never changed.
Prints a JSON summary.
"""
import hashlib
import html
import socket
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

LIMIT = 15 * 1024 * 1024  # Artifact limit for one binary file
TARGET = 14 * 1024 * 1024  # aim below the limit to leave a margin
TEMPLATE = Path(__file__).resolve().parent / "viewer.html"
SETTINGS = ("/printer", "/ebook", "/screen")  # 300, 150, 72 dpi images


def shrink(src: Path, dst: Path):
    """Write a Ghostscript-compressed copy of src to dst; return the setting used, or None."""
    gs = shutil.which("gs")
    if gs is None:
        return None
    for setting in SETTINGS:
        cmd = [gs, "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=pdfwrite",
               f"-dPDFSETTINGS={setting}", f"-sOutputFile={dst}", str(src)]
        if subprocess.run(cmd, capture_output=True).returncode == 0 and dst.is_file() and dst.stat().st_size <= TARGET:
            return setting
    return None


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    pdf = Path(sys.argv[1]).expanduser().resolve()
    root = Path(sys.argv[2]).expanduser().resolve()
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", pdf.stem)[:40] or "pdf"
    digest = hashlib.sha1(str(pdf).encode()).hexdigest()[:8]
    out = root / "show-pdf" / f"{stem}-{digest}"
    if not pdf.is_file():
        print(json.dumps({"ok": False, "error": f"not found: {pdf}"}))
        return 1
    with pdf.open("rb") as f:
        if f.read(5) != b"%PDF-":
            print(json.dumps({"ok": False, "error": f"not a PDF: {pdf}"}))
            return 1
    size = pdf.stat().st_size
    out.mkdir(parents=True, exist_ok=True)
    doc = out / "doc.pdf"
    compressed = None
    if size > LIMIT:
        compressed = shrink(pdf, doc)
        if compressed is None:
            doc.unlink(missing_ok=True)
            why = "Ghostscript (gs) not found" if shutil.which("gs") is None else "still over the limit at /screen"
            print(json.dumps({"ok": False, "error": f"too large: {size} bytes (limit 15MB); {why}", "size": size}))
            return 1
    else:
        shutil.copyfile(pdf, doc)
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("__TITLE__", html.escape(pdf.name)).replace("__HOST__", html.escape(socket.gethostname().split(".")[0])).replace("__SOURCE__", html.escape(str(pdf)))
    (out / "index.html").write_text(page, encoding="utf-8")
    print(json.dumps({
        "ok": True,
        "title": pdf.name,
        "source": str(pdf),
        "size": size,
        "published_size": doc.stat().st_size,
        "compressed": compressed,
        "file_path": str(out / "index.html"),
        "files": {"doc.pdf": str(out / "doc.pdf")},
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
