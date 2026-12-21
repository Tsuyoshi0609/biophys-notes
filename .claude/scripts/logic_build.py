"""論理グラフを作る（_quarto.yml の pre-render が render の前に打つ）。Python 3.9 以上・標準ライブラリだけ。

    python3 .claude/scripts/logic_build.py

書くもの: _logic/graph.json（git で追わない。_filters/logic.lua が読む）
  labels   id → {page, node}            参照の行き先（式は、それを含む主張）
  nodes    主張の一覧                    id・種類・名前・ページ・分野・依る主張・依る仮定（推移的に）・PCA の 2 成分の座標（pca）・Sugiyama 法の層（layer）
  fields   分野の一覧（目次の順）          id（ページの一番上のフォルダ）・名前（そのフォルダの index.qmd の題）

PCA: 主張 i の特徴を「主張 j が i の祖先・i 自身・i の子孫なら 1」の N 次元のベクトルにし、中心化して
第 1・第 2 主成分に射影する（共分散行列の固有ベクトルを冪乗法で求める。符号は最大の成分が正になる向きに決める）。
前提と帰結を多く共有する主張ほど近くに置かれる。
  pages    ページ → {title, url, private}
  parts    部の一覧（目次の順）            入口のページ・その部のページ（トップの目次 ::: {.site-contents} が使う）
  paths    目的ごとの読む順（reading_paths.py）   区間の問い・ページの題とリンク（「このサイトについて」の ::: {.reading-paths} が使う）
  terms    専門用語の索引（terms.py）      英語と行き先の id・五十音順とアルファベット順の並び（::: {.term-index} と用語の印が使う）

非公開のページ（_quarto-private.yml の目次）は、QUARTO_PROFILE に private があるときだけ入れる。
公開の render（GitHub Actions を含む）では、非公開のページの名前もグラフに入らない。
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import logic  # noqa: E402
import pages  # noqa: E402
import reading_paths  # noqa: E402
import terms  # noqa: E402

OUT = pages.ROOT / "_logic" / "graph.json"


def profiles() -> set:
    return {p.strip() for p in os.environ.get("QUARTO_PROFILE", "").split(",") if p.strip()}


def descendants(dep: dict, nid: str) -> set:
    rev = {}
    for v, ds in dep.items():
        for d in ds:
            rev.setdefault(d, []).append(v)
    return logic.ancestors(rev, nid)


def top_eigvecs(C: list, k: int = 2, iters: int = 500) -> list:
    """対称行列 C の固有値の大きい順に k 本の固有ベクトル（冪乗法と減次。決まった初期値で決定的）。"""
    n = len(C)
    C = [row[:] for row in C]
    out = []
    for r in range(k):
        v = [1.0 + 0.01 * ((i * 7 + r * 3) % 11) for i in range(n)]
        lam = 0.0
        for _ in range(iters):
            w = [sum(C[i][j] * v[j] for j in range(n)) for i in range(n)]
            norm = math.sqrt(sum(x * x for x in w))
            if norm < 1e-12:
                w, norm = [0.0] * n, 0.0
                break
            v = [x / norm for x in w]
            lam = norm
        if norm == 0.0:
            out.append([0.0] * n)
            continue
        big = max(range(n), key=lambda i: abs(v[i]))
        if v[big] < 0:
            v = [-x for x in v]
        out.append(v)
        for i in range(n):
            for j in range(n):
                C[i][j] -= lam * v[i] * v[j]
    return out


def pca(ids: list, dep: dict) -> dict:
    n = len(ids)
    if n == 0:
        return {}
    index = {v: i for i, v in enumerate(ids)}
    X = []
    for v in ids:
        row = [0.0] * n
        for u in logic.ancestors(dep, v) | descendants(dep, v) | {v}:
            row[index[u]] = 1.0
        X.append(row)
    mean = [sum(X[i][j] for i in range(n)) / n for j in range(n)]
    Xc = [[X[i][j] - mean[j] for j in range(n)] for i in range(n)]
    C = [[sum(Xc[k][i] * Xc[k][j] for k in range(n)) / n for j in range(n)] for i in range(n)]
    vecs = top_eigvecs(C, 2)
    return {v: [round(sum(Xc[i][j] * vecs[a][j] for j in range(n)), 6) for a in range(2)] for i, v in enumerate(ids)}


def layers(ids: list, dep: dict) -> dict:
    """Sugiyama 法の層の割り当て（最長経路）: 依るものが無い主張を 0 とし、各主張は依る主張の層の最大 + 1。"""
    memo = {}

    def depth(v):
        if v not in memo:
            memo[v] = 0                      # 輪があっても止まる（輪は check.py が落とす）
            memo[v] = 1 + max((depth(d) for d in dep.get(v, [])), default=-1)
        return memo[v]
    return {v: depth(v) for v in ids}


def field_of(page: str) -> str:
    return page.split("/")[0] if "/" in page else "top"


def parts_of(listed: list) -> list:
    """部（入口に ::: {.part-pages} を置いたフォルダ）と、その下のページ。ページは、いちばん近い部に入れる。"""
    found = [{"index": p, "pages": []} for p in listed
             if p.endswith("/index.qmd") and "{.part-pages}" in (pages.ROOT / p).read_text(encoding="utf-8")]
    folder = {x["index"]: x["index"][:-len("index.qmd")] for x in found}
    for p in listed:
        near = [x for x in found if p != x["index"] and p.startswith(folder[x["index"]])]
        if near and p not in folder:
            max(near, key=lambda x: len(folder[x["index"]]))["pages"].append(p)
    return found


def build(include_private: bool) -> dict:
    public = pages.chapters("_quarto.yml")
    private = pages.private_pages() if include_private else set()
    listed = [p for p in public + sorted(private) if (pages.ROOT / p).is_file()]
    graph = logic.read([pages.ROOT / p for p in listed])
    dep = logic.deps(graph)
    coords = pca(sorted(graph["nodes"]), dep)
    layer = layers(sorted(graph["nodes"]), dep)
    nodes = []
    for nid, n in graph["nodes"].items():
        anc = logic.ancestors(dep, nid)
        nodes.append({"id": nid, "kind": n["kind"], "kind_name": logic.KINDS[n["kind"]], "name": n["name"],
                      "page": n["page"], "field": field_of(n["page"]), "pca": coords[nid], "layer": layer[nid], "cited": n["cited"], "source": n["source"], "deps": dep[nid],
                      "assumptions": sorted(a for a in anc if graph["nodes"][a]["kind"] in ("asm", "law")),
                      "private": n["page"] in private})
    page_info = {}
    for p in listed:
        page_info[p] = {"title": pages.title_of(pages.ROOT / p), "url": p[:-4] + ".html", "private": p in private,
                        "claims": graph["claims"].get(p, [])}    # _filters/logic.lua が、.claims の畳みの題に順に使う
    order = {p: i for i, p in enumerate(listed)}
    nodes.sort(key=lambda n: (order[n["page"]], n["id"]))
    fields = []
    for p in listed:
        f = field_of(p)
        if f not in [x["id"] for x in fields]:
            idx = pages.ROOT / f / "index.qmd"
            fields.append({"id": f, "name": pages.title_of(idx) if idx.exists() else f})
    used = {n["field"] for n in nodes}
    fields = [x for x in fields if x["id"] in used]
    return {"labels": graph["labels"], "nodes": nodes, "pages": page_info, "order": listed, "fields": fields,
            "parts": parts_of(listed), "terms": terms.index(listed), "paths": reading_paths.index()}


def main() -> int:
    data = build("private" in profiles())
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    print(f"logic_build: 主張 {len(data['nodes'])} 個・ページ {len(data['pages'])} 個 → {OUT.relative_to(pages.ROOT)}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
