#!/usr/bin/env python3
"""Prepare a Markdown file for publishing as an Artifact viewer.

usage: prepare.py <md path> <work root>

Writes <work root>/show-md/<name>-<hash>/index.html: the viewer with the
Markdown text embedded (rendered in the browser, GitHub style, with math).
Local images referenced by the Markdown are copied next to it under assets/.
The same Markdown path always maps to the same folder, so republishing it
keeps one artifact. Prints a JSON summary.
"""
import hashlib
import html
import socket
import json
import re
import shutil
import sys
from pathlib import Path

LIMIT = 15 * 1024 * 1024  # Artifact limit for one file
TEMPLATE = Path(__file__).resolve().parent / "viewer.html"
IMAGE_RE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)|<img\b[^>]*\bsrc=[\"']([^\"']+)[\"']", re.I)


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    md = Path(sys.argv[1]).expanduser().resolve()
    root = Path(sys.argv[2]).expanduser().resolve()
    if not md.is_file():
        print(json.dumps({"ok": False, "error": f"not found: {md}"}))
        return 1
    try:
        text = md.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(json.dumps({"ok": False, "error": f"not UTF-8 text: {md}"}))
        return 1
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", md.stem)[:40] or "md"
    digest = hashlib.sha1(str(md).encode()).hexdigest()[:8]
    out = root / "show-md" / f"{stem}-{digest}"
    out.mkdir(parents=True, exist_ok=True)

    images, files, missing = {}, {}, []
    for m in IMAGE_RE.finditer(text):
        ref = m.group(1) or m.group(2)
        if re.match(r"^(?:[a-z][a-z0-9+.-]*:|#|/)", ref, re.I) or ref in images:
            continue
        src = (md.parent / ref.split("#")[0].split("?")[0]).resolve()
        if not src.is_file() or src.stat().st_size > LIMIT:
            missing.append(ref)
            continue
        name = f"assets/{len(images)}-{re.sub(r'[^A-Za-z0-9._-]+', '_', src.name)}"
        (out / "assets").mkdir(exist_ok=True)
        shutil.copyfile(src, out / name)
        images[ref] = name
        files[name] = str(out / name)

    payload = json.dumps({"text": text, "images": images}, ensure_ascii=False)
    payload = payload.replace("</", "<\\/").replace("<!--", "<\\!--")
    page = TEMPLATE.read_text(encoding="utf-8")
    page = (page.replace("__TITLE__", html.escape(md.name))
                .replace("__HOST__", html.escape(socket.gethostname().split(".")[0]))
                .replace("__SOURCE__", html.escape(str(md)))
                .replace("__PAYLOAD__", payload))
    if len(page.encode()) > 16 * 1024 * 1024:
        print(json.dumps({"ok": False, "error": "too large for one page (16MB)"}))
        return 1
    (out / "index.html").write_text(page, encoding="utf-8")
    print(json.dumps({
        "ok": True,
        "title": md.name,
        "source": str(md),
        "lines": text.count("\n") + 1,
        "file_path": str(out / "index.html"),
        "files": files,
        "missing_images": missing,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
