"""論理グラフを作る（_quarto.yml の pre-render が render の前に打つ）。Python 3.9 以上・標準ライブラリだけ。

    python3 .claude/scripts/logic_build.py

書くもの: _logic/graph.json（git で追わない。_filters/logic.lua が読む）
  labels   id → {page, node}            参照の行き先（式は、それを含む主張）
  nodes    主張の一覧                    id・種類・名前・ページ・依る主張・依る仮定（推移的に）
  pages    ページ → {title, url, prereq, used_in}
           prereq は、このページの主張が依る主張のあるページ（前提）、used_in は逆向き（このページを使うページ）

非公開のページ（_quarto-private.yml の目次）は、QUARTO_PROFILE に private があるときだけ入れる。
公開の render（GitHub Actions を含む）では、非公開のページの名前もグラフに入らない。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import logic  # noqa: E402
import pages  # noqa: E402

OUT = pages.ROOT / "_logic" / "graph.json"


def profiles() -> set:
    return {p.strip() for p in os.environ.get("QUARTO_PROFILE", "").split(",") if p.strip()}


def build(include_private: bool) -> dict:
    public = pages.chapters("_quarto.yml")
    private = pages.private_pages() if include_private else set()
    listed = [p for p in public + sorted(private) if (pages.ROOT / p).is_file()]
    graph = logic.read([pages.ROOT / p for p in listed])
    dep = logic.deps(graph)
    nodes = []
    for nid, n in graph["nodes"].items():
        anc = logic.ancestors(dep, nid)
        nodes.append({"id": nid, "kind": n["kind"], "kind_name": logic.KINDS[n["kind"]], "name": n["name"],
                      "page": n["page"], "cited": n["cited"], "source": n["source"], "deps": dep[nid],
                      "assumptions": sorted(a for a in anc if graph["nodes"][a]["kind"] == "asm"),
                      "private": n["page"] in private})
    page_info = {}
    for p in listed:
        page_info[p] = {"title": pages.title_of(pages.ROOT / p), "url": p[:-4] + ".html",
                        "prereq": set(), "used_in": set(), "private": p in private}
    for n in nodes:
        for d in n["deps"]:
            dp = graph["nodes"][d]["page"]
            if dp != n["page"]:
                page_info[n["page"]]["prereq"].add(dp)
                page_info[dp]["used_in"].add(n["page"])
    order = {p: i for i, p in enumerate(listed)}
    for info in page_info.values():
        info["prereq"] = sorted(info["prereq"], key=order.get)
        info["used_in"] = sorted(info["used_in"], key=order.get)
    nodes.sort(key=lambda n: (order[n["page"]], n["id"]))
    return {"labels": graph["labels"], "nodes": nodes, "pages": page_info}


def main() -> int:
    data = build("private" in profiles())
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    print(f"logic_build: 主張 {len(data['nodes'])} 個・ページ {len(data['pages'])} 個 → {OUT.relative_to(pages.ROOT)}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
