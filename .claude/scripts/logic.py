"""主張（定義・仮定・補題・定理・命題・系）と、その間の依存を読む。Python 3.9 以上・標準ライブラリだけ。

ページの書き方（.claude/guides/page-format.md）: 主張は、それを説明した節の終わりの ::: {.claims} にまとめる（読む流れには置かない）
    :::: {.claims}
    ::: {#thm-perron-frobenius}
    ## Perron–Frobenius
    主張。
    :::

    ::: {.proof}
    @def-irreducible と @asm-markov から …
    :::
    ::::

- 主張の id は def・asm・law・lem・thm・prp・cor のどれかで始める。仮定（asm）・法則（law）は最後の段落が名前、ほかは中の「## 」が名前
- 具体例（exm）は主張ではない。グラフに入れず、主張が具体例に依ることも許さない
- 補題・定理・命題・系は、すぐ後ろに証明（.proof）を置く。文献の結果をそのまま使うなら、証明の代わりに
  `{#thm-x .cited source="著者 年, 定理 1.1"}` と書く
- 依存は、主張とその証明の中の参照（@def-…・@thm-…・@eq-…）。式の参照は、その式を含む主張への依存になる
- .claims の外に置いた主張は problems() が拾う（_filters/logic.lua が .claims と証明を折りたたむ）
"""
from __future__ import annotations

import re
from pathlib import Path

import pages

KINDS = {"def": "定義", "asm": "仮定", "law": "法則", "lem": "補題", "thm": "定理", "prp": "命題", "cor": "系"}
NEEDS_PROOF = {"lem", "thm", "prp", "cor"}
BASE = {"def", "asm", "law"}          # 証明の無い主張。依ってよいのは互いだけ
CAPTION_NAMED = {"asm", "law"}        # 名前が最後の段落にある種類（Quarto の独自の参照の種類）
# 例の系（見せるために選んだ系）の名前。主張（定義・仮定・定理…）の文に出たら、それは具体例なので exm- にする（.claude/guides/page-format.md）
CONCRETE = ("二重井戸", "U/B/F", "ほどけ", "折りたたみ", "examples.ubf", "examples/ubf")
OPEN_RE = re.compile(r"^(:{3,})\s*\{(.*)\}\s*$")
CLOSE_RE = re.compile(r"^(:{3,})\s*$")
ID_RE = re.compile(r"#((%s)-[\w-]+)" % "|".join(KINDS))
EQ_DEF_RE = re.compile(r"\{#(eq-[\w-]+)")
REF_RE = re.compile(r"(?<![\w@])-?@((?:%s|eq|exm)-[\w-]*\w)" % "|".join(KINDS))
EXM_RE = re.compile(r"#(exm-[\w-]+)")
SOURCE_RE = re.compile(r'source="([^"]*)"')
CLAIMS_RE = re.compile(r"(?:^|\s)\.claims(?:\s|$)")   # 主張のまとめの囲み。中の塊は、外側の塊と同じに読む


def blocks(text: str) -> list:
    """一番外側の ::: の塊と、.claims の囲みのすぐ内側の塊: {attrs, start, end, body, in_claims, claims_at}
    （行は 0 始まり、end は閉じの行。claims_at は囲みの始まりの行で、囲みの外なら None）。始まりの行の順に並べる。"""
    lines = text.split("\n")
    out, stack = [], []
    for i, line in enumerate(lines):
        s = line.strip()
        m = OPEN_RE.match(s)
        if m:
            stack.append((i, m.group(2)))
            continue
        if CLOSE_RE.match(s) and stack:
            start, attrs = stack.pop()
            if all(CLAIMS_RE.search(a) for _, a in stack):
                out.append({"attrs": attrs, "start": start, "end": i, "body": "\n".join(lines[start + 1:i]),
                            "in_claims": bool(stack), "claims_at": stack[0][0] if stack else None})
    out.sort(key=lambda b: b["start"])
    return out


KIND_OF_RE = re.compile(r"#(%s|exm)-" % "|".join(KINDS))


def claims_titles(text: str) -> list:
    """.claims の囲みごとの畳みの題（「この節の定義と定理」など）を、ページに出る順に。中に入っている種類だけを、出てくる順に挙げる。"""
    bl = blocks(text)
    out = []
    for w in bl:
        if w["in_claims"] or not CLAIMS_RE.search(w["attrs"]):
            continue
        names = []
        for b in bl:
            m = KIND_OF_RE.search(b["attrs"]) if b["claims_at"] == w["start"] else None
            name = (KINDS.get(m.group(1)) or "具体例") if m else None
            if name and name not in names:
                names.append(name)
        out.append("この節の" + ("と".join(names) if len(names) <= 2 else "・".join(names)) if names else "この節のまとめ")
    return out


def name_of(kind: str, body: str) -> str:
    if kind in CAPTION_NAMED:
        paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        return paras[-1].replace("\n", " ") if paras else ""
    m = re.search(r"^##\s+(.+?)\s*$", body, re.M)
    return m.group(1) if m else ""


def read(page_paths: list) -> dict:
    """ページの主張を読む。{nodes, labels, problems, claims}。problems は (ページ, 行, 文)、claims はページごとの畳みの題の並び。"""
    nodes, labels, problems, claims = {}, {}, [], {}
    for path in page_paths:
        page = pages.rel(path)
        body, _ = pages.masked(pages.strip_front_matter(path.read_text(encoding="utf-8")))
        lines = body.split("\n")
        bl = blocks(body)
        claims[page] = claims_titles(body)
        for b in bl:
            e = EXM_RE.search(b["attrs"])
            if e:
                labels[e.group(1)] = {"page": page, "node": None, "example": True}
                for eq in EQ_DEF_RE.findall(b["body"]):
                    labels[eq] = {"page": page, "node": None, "example": True}
        for k, b in enumerate(bl):
            m = ID_RE.search(b["attrs"])
            if not m:
                continue
            nid, kind = m.group(1), m.group(2)
            cited = ".cited" in b["attrs"]
            src = SOURCE_RE.search(b["attrs"])
            proof = None
            if k + 1 < len(bl) and ".proof" in bl[k + 1]["attrs"]:
                between = lines[b["end"] + 1:bl[k + 1]["start"]]
                if not any(x.strip() for x in between):
                    proof = bl[k + 1]
            text = b["body"] + ("\n" + proof["body"] if proof else "")
            node = {"id": nid, "kind": kind, "name": name_of(kind, b["body"]), "page": page, "line": b["start"] + 1,
                    "in_claims": b["in_claims"],
                    "cited": cited, "source": src.group(1) if src else "", "has_proof": proof is not None,
                    "refs": sorted(set(REF_RE.findall(text)) - {nid}),
                    "concrete": sorted({w for w in CONCRETE if w in b["body"]})}
            if nid in nodes:
                problems.append((page, b["start"] + 1, f"{nid} は {nodes[nid]['page']} にもある"))
            nodes[nid] = node
            labels[nid] = {"page": page, "node": nid}
            for eq in EQ_DEF_RE.findall(text):
                labels[eq] = {"page": page, "node": nid}
        for eq in EQ_DEF_RE.findall(body):
            labels.setdefault(eq, {"page": page, "node": None})
    return {"nodes": nodes, "labels": labels, "problems": problems, "claims": claims}


def deps(graph: dict) -> dict:
    """主張 → 直接に依る主張（式の参照は、その式を含む主張へ）。"""
    out = {}
    for nid, n in graph["nodes"].items():
        ds = set()
        for r in n["refs"]:
            lab = graph["labels"].get(r)
            if lab and lab["node"] and lab["node"] != nid:
                ds.add(lab["node"])
        out[nid] = sorted(ds)
    return out


def cycles(dep: dict) -> list:
    """依存の輪（見つかった輪ごとに id の並び）。"""
    color, stack, found = {}, [], []

    def visit(v):
        color[v] = 1
        stack.append(v)
        for w in dep.get(v, []):
            if color.get(w) == 1:
                found.append(stack[stack.index(w):] + [w])
            elif not color.get(w):
                visit(w)
        stack.pop()
        color[v] = 2

    for v in sorted(dep):
        if not color.get(v):
            visit(v)
    return found


def ancestors(dep: dict, nid: str) -> set:
    seen, todo = set(), list(dep.get(nid, []))
    while todo:
        v = todo.pop()
        if v not in seen:
            seen.add(v)
            todo.extend(dep.get(v, []))
    return seen


def problems(graph: dict, private: set) -> list:
    """論理の決まりに外れた所: (ページ, 行, 文)。"""
    out = list(graph["problems"])
    nodes, dep = graph["nodes"], deps(graph)
    for nid, n in sorted(nodes.items()):
        where = (n["page"], n["line"])
        if not n.get("in_claims"):
            out.append((*where, f"{nid} が読む流れの中にある。主張は、それを説明した節の終わりの :::: {{.claims}} にまとめる"
                                "（本文は地の文で説明する。.claude/guides/page-format.md）"))
        if n["kind"] in NEEDS_PROOF and not n["has_proof"] and not n["cited"]:
            out.append((*where, f"{nid} に証明（すぐ後ろの ::: {{.proof}}）が無い。文献の結果なら .cited と source を付ける"))
        if n.get("concrete"):
            out.append((*where, f"{nid} の文が特定の系（{'・'.join(n['concrete'])}）を指している。具体例なら ::: {{#exm-…}} にし、"
                                "一般の主張なら特定の系を出さずに書く（具体例は論理グラフに入れない）"))
        if n["cited"] and not n["source"]:
            out.append((*where, f"{nid} は .cited なのに source=\"…\" が無い"))
        if n["kind"] in NEEDS_PROOF and n["has_proof"] and not dep[nid]:
            out.append((*where, f"{nid} の主張と証明が、どの定義・仮定・定理・式も参照していない（導出の根拠を書く）"))
        if n["kind"] in BASE:
            bad = [d for d in dep[nid] if nodes[d]["kind"] not in BASE]
            if bad:
                out.append((*where, f"{nid}（{KINDS[n['kind']]}）が定理などに依っている: {', '.join(bad)}"))
        for r in n["refs"]:
            if r not in graph["labels"]:
                out.append((*where, f"{nid} の参照 @{r} の指す先が無い"))
            elif graph["labels"][r].get("example"):
                out.append((*where, f"{nid} が具体例 @{r} に依っている（具体例は主張の根拠にしない。一般の主張を立てて参照する）"))
        if n["page"] not in private:
            leak = [d for d in dep[nid] if nodes[d]["page"] in private]
            if leak:
                out.append((*where, f"公開のページの {nid} が非公開のページの主張に依っている: {', '.join(leak)}"))
    for cyc in cycles(dep):
        n = nodes[cyc[0]]
        out.append((n["page"], n["line"], "依存の輪: " + " → ".join(cyc)))
    return out
