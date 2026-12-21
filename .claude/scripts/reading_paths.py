"""目的ごとの読む順（progress/plans/reading-paths.toml）を読み、公開したページの題とリンクを入れる。

logic_build.py が index() を _logic/graph.json に書き、_filters/logic.lua が「このサイトについて」の ::: {.reading-paths} に並べる。
check.py が problems() を path として出す。Python 3.11 以上（tomllib）。標準ライブラリだけ。
"""
from __future__ import annotations

import tomllib

import page_graph
import pages

SOURCE = pages.ROOT / "progress" / "plans" / "reading-paths.toml"
WHERE = "progress/plans/reading-paths.toml"


def load() -> dict:
    if not SOURCE.is_file():
        return {"titles": {}, "path": []}
    data = tomllib.loads(SOURCE.read_text(encoding="utf-8"))
    return {"titles": data.get("titles", {}), "path": data.get("path", [])}


def published() -> dict:
    """公開したページ（目次にあり、下書きでない）。名前 → ルートからの相対のパス。"""
    listed = set(pages.chapters("_quarto.yml"))
    return {name: pages.rel(p) for name, p in page_graph.content().items() if pages.rel(p) in listed and not page_graph.is_draft(p)}


def index() -> list:
    data, done = load(), published()
    out = []
    for path in data["path"]:
        parts = [{"ask": part["ask"], "pages": [
            {"title": pages.title_of(pages.ROOT / done[n]), "page": done[n]} if n in done else {"title": data["titles"].get(n, n)}
            for n in part["pages"]]} for part in path["part"]]
        every = [x for part in parts for x in part["pages"]]
        out.append({"name": path["name"], "goal": path["goal"], "parts": parts,
                    "total": len(every), "done": sum("page" in x for x in every)})
    return out


def problems() -> list:
    try:
        data = load()
    except tomllib.TOMLDecodeError as e:
        return [f"TOML として読めない: {e}"]
    done, out = published(), []
    try:
        needs = {name: {n["page"] for n in ns} for name, ns in page_graph.record().items()}
    except page_graph.Stop:
        needs = {}                                      # page-graph.toml の誤りは graph が出す
    used = set()
    for path in data["path"]:
        name = path.get("name", "（名前の無い道）")
        if not path.get("name") or not path.get("goal") or not path.get("part") or any(not q.get("ask") or not q.get("pages") for q in path["part"]):
            out.append(f"{name}: name・goal・part（ask と pages）のどれかが無い")
            continue
        seen = set()
        for n in (n for q in path["part"] for n in q["pages"]):
            if n in seen:
                out.append(f"{name}: {n} が 2 回ある")
            if n not in done and n not in data["titles"]:
                out.append(f"{name}: {n} は公開したページでなく、[titles] に題も無い")
            late = sorted(needs.get(n, set()) - seen)
            if late:
                out.append(f"{name}: {n} の前に、それが依る {'・'.join(late)} を置く（page-graph.toml）")
            seen.add(n)
        used |= seen
    for n in data["titles"]:
        if n in done:
            out.append(f"[titles] の {n} は公開した。題はページから入るので、行を消す")
        elif n not in used:
            out.append(f"[titles] の {n} は、どの道にも無い")
    return out
