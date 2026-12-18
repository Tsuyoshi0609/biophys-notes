"""下書きのページを公開の状態にする（push はしない）。

    .venv/bin/python .claude/scripts/publish_page.py <部>/<名前>.qmd

すること:
  - <!-- TODO が残っていれば、何も変えずに止まる
  - 構成の決まり（.claude/rules/structure.md。check.py の structure）に外れていれば、何も変えずに止まる
  - 頭の draft: true を消す
  （部の入口の一覧は ::: {.part-pages} が目次から自動で作るので、ここでは触らない）
標準出力の最後の行は JSON。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    page = (ROOT / sys.argv[1]).resolve()
    if not page.is_file() or page.suffix != ".qmd":
        print(json.dumps({"status": 1, "error": f"{sys.argv[1]} が無い"}, ensure_ascii=False))
        return 1
    text = page.read_text(encoding="utf-8")
    todos = [i + 1 for i, line in enumerate(text.splitlines()) if "<!-- TODO" in line]
    if todos:
        print(json.dumps({"status": 1, "error": f"TODO が残っている（行 {todos}）"}, ensure_ascii=False))
        return 1
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import check
    import pages
    if check.is_content_page(str(page.relative_to(ROOT))):
        body, _ = pages.masked(pages.strip_front_matter(text))
        bad = check.structure_problems(body)
        if bad:
            print(json.dumps({"status": 1, "error": "構成の決まりに外れている: " + " / ".join(bad)}, ensure_ascii=False))
            return 1
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        print(json.dumps({"status": 1, "error": "頭（--- … ---）が無い"}, ensure_ascii=False))
        return 1
    head = m.group(1)
    new_head = re.sub(r"^draft:\s*true\s*\n?", "", head + "\n", flags=re.M).rstrip("\n")
    page.write_text(f"---\n{new_head}\n---\n" + text[m.end():], encoding="utf-8")

    print(json.dumps({"status": 0, "page": str(page.relative_to(ROOT)), "was_draft": new_head != head}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
