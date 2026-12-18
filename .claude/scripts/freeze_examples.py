"""examples/ を読むページの _freeze/ を、examples/ が変わったら捨てる（Quarto の freeze は .qmd の中身しか見ないため）。

    python3 .claude/scripts/freeze_examples.py prepare   # render の前: examples/ が変わっていれば、読むページの _freeze/ を消す
    python3 .claude/scripts/freeze_examples.py mark      # render の後: いまの examples/ の hash を _freeze/examples.md5 に書く
    python3 .claude/scripts/freeze_examples.py stale     # check.py が使う: 古ければ読むページの一覧を出して 1 で終わる
"""
from __future__ import annotations

import hashlib
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pages  # noqa: E402

MARK = pages.ROOT / "_freeze" / "examples.md5"
USES_RE = re.compile(r"^\s*(?:from|import)\s+examples\b", re.M)


def digest() -> str:
    h = hashlib.md5()
    for f in sorted((pages.ROOT / "examples").rglob("*.py")):
        h.update(f.relative_to(pages.ROOT).as_posix().encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def users() -> list:
    return [p for p in pages.walk() if USES_RE.search(p.read_text(encoding="utf-8"))]


def is_stale() -> bool:
    return bool(users()) and (not MARK.exists() or MARK.read_text().strip() != digest())


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "prepare":
        if is_stale():
            for p in users():
                d = pages.ROOT / "_freeze" / pages.rel(p)[:-4]
                if d.exists():
                    shutil.rmtree(d)
                    print(f"examples/ が変わったので捨てた: {d.relative_to(pages.ROOT)}", file=sys.stderr)
        return 0
    if cmd == "mark":
        MARK.parent.mkdir(exist_ok=True)
        MARK.write_text(digest() + "\n")
        return 0
    if cmd == "stale":
        if is_stale():
            print("\n".join(pages.rel(p) for p in users()))
            return 1
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
