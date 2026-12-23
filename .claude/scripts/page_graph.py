"""ページどうしの依存のグラフを見る・確かめる・読み手に判定させる材料を作る。決まりと判断基準は .claude/guides/page-deps.md。

    .venv/bin/python .claude/scripts/page_graph.py show
        依存の一覧と、輪があるか。判定を終えたページは progress/plans/page-graph.toml の記録、まだのページは構成案の「> 前提:」を使う
    .venv/bin/python .claude/scripts/page_graph.py loops
        輪に入るすべての依存について、要る知識・根拠の文・理由を並べる（スキル lesson-untangle の材料）。輪があれば 1 で終わる
    .venv/bin/python .claude/scripts/page_graph.py pack <名前> <出力のフォルダ>
        1 ページの依存を判定させる材料を作る（スキル lesson-review の「正しさと前提を確かめる人」）。
          page.md   ページの文章。セルの数と文字のマクロを入れ、畳まれた証明と答えも含み、ほかのページへのリンクを外す（リンクが答えを教えるため）
          site.md   ほかのページが説明している用語と主張、まだ無いページの問い、いま分かっている依存（このページから出るものを除く）
          brief.md  依頼文。判断基準は .claude/guides/page-deps.md から、読む人が前から知っていると見てよいかの決め方は progress/policy/scope.md から写す
          deps.md   brief.md から、開いてよいファイルの行を除いたもの（査読の役が、ほかの確かめと一緒に依存を判定するときに読む）
          facts.md  構成案の約束・条件・述べるなら誤ってはいけないこと（構成案があるときだけ。plans.py facts）

依存かどうかは、ここでは決めない。機械がするのは、記録を数えることだけ。
Python 3.11 以上（tomllib）。標準ライブラリだけ。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import logic  # noqa: E402
import pages  # noqa: E402
import plans  # noqa: E402
import reader  # noqa: E402
import terms  # noqa: E402

RECORD = pages.ROOT / "progress" / "plans" / "page-graph.toml"
RULE = pages.ROOT / ".claude" / "guides" / "page-deps.md"
SCOPE = pages.ROOT / "progress" / "policy" / "scope.md"
WHERE = "progress/plans/page-graph.toml"
FIELDS = ("page", "what", "quote", "why")
PART = "（ここに、読む人が動かす図がある。この写しでは省いた）"
PART_RE = re.compile(r"class=\"widget|lesson-frame")
DRAFT_RE = re.compile(r"^draft:\s*true\s*$", re.M)
BRIEF = """あなたは、解説のページ `page.md` を、初めて読む人です。このフォルダで開いてよいのは `page.md` と `site.md` だけです。

このサイトは、1 つの話題を 1 つのページで説明していて、ページどうしの依存が輪にならないようにしています。あなたの報告で、サイトの持ち主が、どのページを先に読んでもらうかと、どこを直すかを決めます。

## 1. 読む（`site.md` を開く前に）

`page.md` を上から読み、ページがほかで得た知識（概念・式・前提）を当てにしている所を挙げて、依存か参照かを、次の判断基準で自分で決めてください。畳まれた証明と答え（`:::` の囲み）も読みます。

{criterion}

### 読む人が前から知っていると見てよいもの

{known}

## 2. つなぐ（`site.md` を開いてから）

依存と判断した知識ごとに、`site.md` のどのページが説明しているかを決め、`site.md` の「いま分かっている依存」に足して、輪ができるかを確かめてください。
骨格なのに、このページも、ほかのどのページも説明していないものは、説明の穴として挙げてください。

## 書き方

日本語で、次の順に、短く。褒め言葉と、無理に作った指摘は要りません。

1. 依存と判断したもの: 知識、根拠の文（1 つを、そのまま引く）、それが無いとページの何が崩れるか、説明しているページ
2. 参照と判断したもの: 言葉、その理由。迷ったものには「迷った」と書く
3. 説明の穴
4. 輪: あるか。あるなら、輪に入るページの並びと、輪を作っている言葉と文

最後の行に、このページから出る依存を `EDGES: ページの名前, ページの名前`（無ければ `EDGES: なし`）の形で 1 行だけ書いてください。
"""


class Stop(Exception):
    pass


def content() -> dict:
    """公開の目次にある、題のページ（部の入口・道具のページを除く）。名前 → 道。"""
    private = pages.private_pages()
    return {p.stem: p for p in pages.walk() if p.name != "index.qmd" and p.parent != pages.ROOT and pages.rel(p) not in private}


def is_draft(path: Path) -> bool:
    return bool(DRAFT_RE.search(path.read_text(encoding="utf-8").split("\n---", 1)[0]))


def record() -> dict:
    """判定の記録。名前 → 依存の並び。"""
    if not RECORD.is_file():
        return {}
    try:
        data = tomllib.loads(RECORD.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise Stop(f"TOML として読めない: {e}")
    out = {}
    for name, v in data.items():
        needs = v.get("needs", []) if isinstance(v, dict) else None
        if needs is None or set(v) - {"needs"}:
            raise Stop(f"[{name}] の下に置けるのは [[{name}.needs]] だけ")
        for n in needs:
            lost = [f for f in FIELDS if not str(n.get(f, "")).strip()]
            if lost:
                raise Stop(f"[[{name}.needs]] に {'・'.join(lost)} が無い")
        out[name] = needs
    return out


def planned(name: str) -> list:
    """構成案の「> 前提:」に書いたページの名前。"""
    p = plans.PLANS / f"{name}.md"
    return plans.prerequisites(plans.parse(p)["meta"]) if p.is_file() else []


def names() -> list:
    """知っているページの名前（並び・構成案・題のページ）。"""
    found = [q.stem for q in sorted(plans.PLANS.glob("*.md")) if not q.name.startswith("_")] + list(content())
    order = plans.series_order()
    return order + [n for n in dict.fromkeys(found) if n not in order]


def edges() -> dict:
    """名前 → 依存の並び。判定を終えたページは記録、まだのページは構成案の前提。"""
    known = record()
    out = {name: [{**n, "judged": True} for n in needs] for name, needs in known.items()}
    for name in names():
        if name not in out:
            out[name] = [{"page": p, "what": "構成案の前提", "quote": "", "why": "", "judged": False} for p in planned(name)]
    return out


def loops(found: dict) -> list:
    return logic.cycles({a: list(dict.fromkeys(n["page"] for n in ns)) for a, ns in found.items()})


def squeeze(text: str) -> str:
    """引いた文と比べるための形。リンク・印・空白の違いを消す。"""
    text = terms.MARK_RE.sub(lambda m: m.group(1), reader.unlinked(text))
    return re.sub(r"[\s*]+", "", text)


def shown(path: Path) -> str:
    """読む人に見える文章。セルの数と文字のマクロを入れる。畳まれて出るものも残す。"""
    table = reader.macros()
    t = pages.strip_front_matter(reader.rendered(path)).lstrip("\n")
    t = re.sub(r"(?ms)^(```+|~~~+).*?^\1\s*$", lambda m: PART if PART_RE.search(m.group(0)) else "", t)
    t = re.sub(r"(?s)<script.*?</script>|<!--.*?-->", "", t)
    t = re.sub(r"(?s)<(div|iframe)\b[^>]*(?:class=\"widget|lesson-frame)[^>]*>.*?</\1>", PART, t)
    t = terms.expand(reader.unlinked(t))
    t = re.sub(r"\$[^$]*\$", lambda m: reader.expand(m.group(0), table), t)
    return f"# {pages.title_of(path)}\n\n" + re.sub(r"\n{3,}", "\n\n", t).strip() + "\n"


def problems() -> tuple:
    """(落とすもの, 知らせるだけのもの)。どちらも (場所, 何が問題か)。"""
    try:
        known, found = record(), edges()
    except Stop as e:
        return [(WHERE, str(e))], []
    bad, notes, paths = [], [], content()
    drafts = {n for n, p in paths.items() if is_draft(p)}
    for name, needs in known.items():
        if name not in paths:
            bad.append((WHERE, f"[{name}] のページが無い（名前を変えたなら、記録も直す）"))
            continue
        raw = paths[name].read_text(encoding="utf-8")
        flow, body = pages.flow(raw), squeeze(raw) + squeeze(shown(paths[name]))
        for n in needs:
            if n["page"] == name or n["page"] not in paths:
                (notes if name in drafts else bad).append((WHERE, f"{name} が依存する {n['page']} は、{'自分自身である' if n['page'] == name else 'まだ無いページである'}"))
            elif not re.search(r"\]\([^)\s]*\b" + re.escape(n["page"]) + r"\.qmd[^)\s]*\)", flow):
                (notes if name in drafts else bad).append((pages.rel(paths[name]), f"{n['page']} に依存しているのに、本文にリンクが無い（「{n['what']}」を初めて使う所に付ける）"))
            if squeeze(n["quote"]) not in body:
                bad.append((WHERE, f"{name} の根拠の文が、今のページに無い（「{n['quote'][:30]}…」）。依存を判定し直す（スキル lesson-review の「正しさと前提を確かめる人」）"))
    for name in paths:
        if name not in known and name not in drafts:
            bad.append((pages.rel(paths[name]), f"依存を判定した記録が無い（スキル lesson-review の「正しさと前提を確かめる人」に読ませ、{WHERE} に書く）"))
    for loop in loops(found):
        fixed = all(n in paths and n not in drafts for n in loop)
        (bad if fixed else notes).append((WHERE, f"依存の輪: {' → '.join(loop)}。スキル lesson-untangle で切る"))
    return bad, notes


def section(path: Path, head: str) -> str:
    m = re.search(rf"^## {re.escape(head)}\n(.*?)(?=^## |\Z)", path.read_text(encoding="utf-8"), re.S | re.M)
    if not m:
        raise Stop(f"{pages.rel(path)} に「## {head}」が無い")
    return m.group(1).strip()


def card(name: str, path: Path, nodes: list) -> str:
    said = [t for t, _ in terms.marks(pages.flow(path.read_text(encoding="utf-8")))]
    has = [f"- {logic.KINDS[n['kind']]}「{n['name']}」" for n in nodes if n["page"] == pages.rel(path)]
    return "\n".join([f"## {name}: {pages.title_of(path)}", "", "意味を説明している用語: " + ("、".join(said) or "なし"), "",
                      "置いている定義と定理:" + ("" if has else " なし"), *([""] + has if has else [])])


def pack(name: str, out: Path) -> dict:
    paths = content()
    if name not in paths:
        raise Stop(f"{name} という題のページが無い")
    frozen = pages.ROOT / "_freeze" / paths[name].relative_to(pages.ROOT).with_suffix("") / "execute-results" / "html.json"
    raw = paths[name].read_text(encoding="utf-8")
    if pages.masked(raw)[1] and (not frozen.is_file() or json.loads(frozen.read_text(encoding="utf-8")).get("hash") != hashlib.md5(raw.encode("utf-8")).hexdigest()):
        raise Stop(f"{pages.rel(paths[name])} の _freeze/ が古い。先に ./scripts/render.sh を打つ（古い文章を読ませることになる）")
    order = [n for n in names() if n != name]
    nodes = list(logic.read([paths[n] for n in paths])["nodes"].values())
    asked = dict(re.findall(r"^\|[^|]*\|\s*`([a-z0-9-]+)`\s*\|[^|]*\|\s*(.+?)\s*\|\s*$", plans.SERIES.read_text(encoding="utf-8"), re.M)) if plans.SERIES.is_file() else {}
    arrows = list(dict.fromkeys(f"- {a} → {n['page']}" for a, ns in edges().items() if a != name for n in ns))
    site = ["# このサイトの、ほかのページ", "", *[card(n, paths[n], nodes) + "\n" for n in order if n in paths],
            "# まだ無いページと、その問い", "", *([f"- {n}: {asked.get(n, '')}" for n in order if n not in paths] or ["- なし"]), "",
            "# いま分かっている依存（左のページを読むのに、右のページの知識が要る）", "", *(arrows or ["- まだ無い"]), "",
            f"（あなたが読む `page.md` の名前は {name} です）"]
    known = "\n".join(l for l in section(SCOPE, "前提として置くこと").split("\n") if "〔" not in l)
    out.mkdir(parents=True, exist_ok=True)
    (out / "page.md").write_text(shown(paths[name]), encoding="utf-8")
    (out / "site.md").write_text("\n".join(site) + "\n", encoding="utf-8")
    text = BRIEF.format(known=known, criterion=section(RULE, "判断基準"))
    (out / "brief.md").write_text(text, encoding="utf-8")
    # 査読の役が依存の判定もするときに読む手順（依頼文の頭の「開いてよいのは」を除いたもの）
    (out / "deps.md").write_text(text.split("\n", 1)[1].lstrip(), encoding="utf-8")
    # 正しさと前提を確かめる人が照らす事実（構成案の約束・条件・述べるなら誤ってはいけないこと）
    known_facts = plans.facts(name)
    if known_facts:
        (out / "facts.md").write_text(known_facts, encoding="utf-8")
    return {"status": 0, "folder": str(out), "page": pages.rel(paths[name])}


def show(only_loops: bool) -> int:
    found = edges()
    rings = loops(found)
    inside = {(a, b) for r in rings for a, b in zip(r, r[1:])}
    for a, ns in found.items():
        mine = [n for n in ns if not only_loops or (a, n["page"]) in inside]
        if mine or (not only_loops and a in record()):
            print(f"{a}{'' if mine else ' → なし'}")
        for n in mine:
            print(f"  → {n['page']}: {n['what']}" + ("" if n["judged"] else "（まだ判定していない）"))
            if only_loops and n["judged"]:
                print(f"      文: {n['quote']}\n      理由: {n['why']}")
        extra = sorted({n["page"] for n in ns if n["judged"]} ^ set(planned(a))) if a in record() else []
        if extra and not only_loops:
            print(f"  構成案の前提と違う: {'、'.join(extra)}")
    for r in rings:
        print("輪: " + " → ".join(r))
    print(f"page_graph: 輪 {len(rings)} 個")
    return 1 if rings else 0


def main() -> int:
    args = sys.argv[1:]
    try:
        if args in (["show"], ["loops"]):
            return show(args == ["loops"])
        if args[:1] == ["pack"] and len(args) == 3:
            print(json.dumps(pack(args[1], Path(args[2])), ensure_ascii=False))
            return 0
    except Stop as e:
        print(json.dumps({"status": 1, "error": str(e)}, ensure_ascii=False))
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
