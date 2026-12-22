"""サイトの決まりを確かめる。問題があれば並べて終了コード 1。

    .venv/bin/python .claude/scripts/check.py

確かめること（決まりは .claude/rules/）:
  notation   notation.toml が正しく、_macros.html・_macros.tex・notation/_table.md が最新。どのページも使っていない文字が無い
             （表には、ページが使う文字だけを置く。.claude/rules/notation.md）
  raw        表にある量を、マクロでなく文字そのもので書いた（\\mathcal{H} → \\Ham）
  macro      表のマクロの書き違い（\\ham → \\Ham）
  toc        ページと目次（_quarto.yml・_quarto-private.yml の book.chapters）がずれている
  label      ラベルの重複・指す先の無い参照
  xref       別のページの式を直接指した（その式を含む定義・定理を指す）／公開のページが非公開のページを指した
  logic      主張の決まり（証明が無い・根拠の参照が無い・依存の輪・出典の無い引用など。.claude/guides/page-format.md）
  freeze     コードのセルのあるページの _freeze/ が古い・examples/ が変わった（render.sh を打つ）
  output     セルが警告・誤り（stderr）を出し、それがページにそのまま出る（_freeze/ の出力を見る）
  color      ページ（本文・コードのセル・図式）に色を直に書いた（.claude/guides/page-figures.md）。
             拾うのは書かれた色の値と色の引数だけ。ライブラリの既定の色は拾えない（tests/test_theme.py が見る）
  look       ページのセルに、図の見た目の設定（字体・matplotlib の rc）を書いた。見た目はテーマ（theme_build.py）で決める
  media      大きすぎるファイル（動画 20 MB・ほか 50 MB まで）
  private    .claude/private-words.txt（git で追わない）の語が公開のページにある
  wording    progress/WORDING.json の avoid（ja）の語が、ページ・ページの部品（media/ の js）・progress/ の md・構成案（docs/plans/）にある。同じ行に決めた呼び方もあれば、
             別名の紹介とみなして拾わない。拾えるのは辞書の語だけ（.claude/rules/wording.md）
  term       用語の印（[**用語**]{.term}。英語を添え、索引の行き先にする）が、辞書に無い・見出しか畳みの中にある・1 ページに 2 つある。
             辞書の用語を主張に置いたページ・使っているページに、本文の文章で意味を定義した印が無い（.claude/guides/page-format.md の「専門用語の印」）。
             辞書に無い用語と、印の場所が定義の文かどうかは拾えない（前者の候補は reader.py lines が並べる）
  graph      ページどうしの依存（progress/plans/page-graph.toml。.claude/guides/page-deps.md）に輪がある・判定した記録の無い公開ページがある・
             根拠の文が今のページに無い（判定が古い）・依存しているページへのリンクが本文に無い。下書きが入る輪は知らせるだけ。
             依存かどうかの判定が正しいかは拾えない（決めるのは、スキル lesson-review の読み手）
  path       目的ごとの読む順（progress/plans/reading-paths.toml）に、題の無い未公開のページ・公開したのに残っている仮の題・2 回出るページがある、
             または、判定を終えたページが、同じ道にある、それの依るページ（page-graph.toml）より前にある。
             道に無い前提は拾わない。道の問いがつながるか、要らないページが無いかも拾えない
  todo       下書きでないページに <!-- TODO が残っている
  heading    ページの題・節の見出しが長い（表示の幅が全角 15 字を超える）か、文の形（です・ます・句点・疑問符・読点・かぎ括弧）をしている。
             見出しは目次で拾い読みする索引のラベル（.claude/guides/page-format.md の「見出し」）。
             拾えるのは長さと文の形だけで、比喩の見出し・2 つの題を並べた見出しは拾えない
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import freeze_examples  # noqa: E402
import logic  # noqa: E402
import notation  # noqa: E402
import notation_build  # noqa: E402
import page_graph  # noqa: E402
import pages  # noqa: E402
import reading_paths  # noqa: E402
import terms  # noqa: E402

ROOT = pages.ROOT
rel = pages.rel
VIDEO_EXT = {".mp4", ".webm", ".mov", ".m4v"}
VIDEO_MAX = 20 * 2**20
FILE_MAX = 50 * 2**20
LABEL_KINDS = "eq|fig|tbl|sec|thm|lem|def|cor|prp|asm|law|exm|exr"
LABEL_DEF_RE = re.compile(r"\{#((?:%s)-[\w-]+)" % LABEL_KINDS)
LABEL_CELL_RE = re.compile(r"^#\|\s*label:\s*((?:%s)-[\w-]+)" % LABEL_KINDS, re.M)
REF_RE = re.compile(r"(?<![\w@])-?@((?:%s)-[\w-]*\w)" % LABEL_KINDS)
CMD_RE = re.compile(r"\\([A-Za-z]+)")
ROLE_REF_RE = re.compile(r"\s*R(?:\.\w|\[)")   # 色の引数の値が、役の名前（_theme/roles.py の R.main・R["main"] など）
# 色の値（#rgb・#rrggbb・rgb()・hsl()）と、色を決める引数・属性（color=・facecolor=・cmap=・fill:・stroke:・background:・\\textcolor{…}）。
# ラベルの {#def-…} と HTML の &#…; は色ではないので外す
COLOR_RE = re.compile(r"(?<![{\w&])#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![\w-])|\b(?:rgba?|hsla?)\("
                      r"|\b\w*colou?rs?\s*[=:]|\b(?:cmap|fill|stroke|background)\s*[=:]|\\(?:text)?color\{")
# 図の見た目の設定（rcParams・rc_context・plt.rc()・字体の指定）。見た目はテーマから作る matplotlibrc だけで決める（.claude/guides/page-figures.md）
LOOK_RE = re.compile(r"\brcParams\b|\brc_context\b|\b(?:plt|mpl|matplotlib)\.rc\(|\bfont_manager\b"
                     r"|\bfont(?:family|name|properties)\s*=|\bfont\.(?:family|sans-serif|serif)\b")

problems: list = []


def report(kind: str, where: str, msg: str) -> None:
    problems.append(f"[{kind}] {where}: {msg}")


def math_spans(text: str):
    """($ の中身, 始まりの位置) を返す。$$…$$ と $…$。"""
    for m in re.finditer(r"\$\$(.+?)\$\$", text, re.S):
        yield m.group(1), m.start()
    rest = re.sub(r"\$\$.+?\$\$", lambda m: " " * len(m.group(0)), text, flags=re.S)
    for m in re.finditer(r"(?<![\\$])\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\d)", rest):
        yield m.group(1), m.start()


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def check_notation() -> list:
    try:
        _, symbols = notation.load()
    except ValueError as e:
        for line in str(e).splitlines():
            report("notation", "notation/notation.toml", line)
        return []
    for b in notation_build.stale():
        report("notation", b, "古い。.venv/bin/python .claude/scripts/notation_build.py を打つ")
    for name, where in notation_build.uses(symbols).items():
        if not where:
            meaning = next(s["meaning"] for s in symbols if s["name"] == name)
            report("notation", "notation/notation.toml",
                   f"\\{name}（{meaning}）はどのページも使っていない。使うページを書くときに足す（.claude/rules/notation.md）")
    return symbols


def check_toc(all_pages: list, private: set) -> None:
    public = pages.chapters("_quarto.yml")
    if not public:
        report("toc", "_quarto.yml", "book.chapters が無い")
    listed = set(public) | private
    have = {rel(p) for p in all_pages}
    for p in sorted(listed - have):
        report("toc", "_quarto.yml" if p in public else "_quarto-private.yml", f"{p} が無い")
    for p in sorted(have - listed):
        report("toc", p, "目次（book.chapters）に無い（目次に出ない）")


def similar(a: str, b: str) -> bool:
    if a.lower() == b.lower():
        return True
    if min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    s, t = (a, b) if len(a) < len(b) else (b, a)
    return any(t[:k] + t[k + 1:] == s for k in range(len(t)))


def stderr_of(frozen_markdown: str) -> list:
    """凍結したセルの出力のうち、stderr（警告・誤り）の塊の中身。ページにそのまま出る。"""
    return re.findall(r"::: \{\.cell-output \.cell-output-stderr\}\n```\n(.*?)\n```", frozen_markdown, re.S)


HEADING_WIDTH = 30   # 表示の幅（全角 2・半角 1）。左の目次で 1 行に収まる目安
SENTENCE_RE = re.compile(r"(です|ます|でした|ません|。|？|\?|！|!)$|[「」『』、]")
DIV_RE = re.compile(r"^(:{3,})\s*(.*)$")
HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)(?:\s*\{[^}]*\})?\s*$")


def shown_width(text: str) -> int:
    """見出しが画面で占める幅。数式は記号を落とした中身で数える。"""
    text = re.sub(r"\$([^$]*)\$", lambda m: re.sub(r"\\[A-Za-z]+|[{}_^\\]", "", m.group(1)), text)
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def check_headings(all_pages: list) -> None:
    """題と、本文の節の見出し（囲みの中の見出し = 主張の名前・畳みの題は除く）が、目次で拾い読みできるラベルか。"""
    for p in all_pages:
        raw = p.read_text(encoding="utf-8")
        found = [(1, pages.title_of(p))] if raw.startswith("---") else []
        body, _ = pages.masked(pages.strip_front_matter(raw))
        depth = 0
        for i, line in enumerate(body.split("\n"), 1):
            d = DIV_RE.match(line.strip())
            if d:
                depth += 1 if d.group(2) else -1
                continue
            h = HEADING_RE.match(line)
            if h and depth == 0:
                found.append((i, h.group(2)))
        for i, text in found:
            if shown_width(text) > HEADING_WIDTH:
                report("heading", f"{rel(p)}:{i}", f"「{text}」は長い（全角 {shown_width(text) / 2:.0f} 字）。"
                       "名詞句で、全角 15 字までに止める（.claude/guides/page-format.md の「見出し」）")
            elif SENTENCE_RE.search(text):
                report("heading", f"{rel(p)}:{i}", f"「{text}」は文の形をしている。主張は本文に書き、見出しは名詞句で止める"
                       "（.claude/guides/page-format.md の「見出し」）")


def check_wording(all_pages: list) -> None:
    """辞書で使わないと決めた言い換えを拾う。決めた呼び方が同じ行にあれば、別名の紹介とみなす。"""
    path = ROOT / "progress" / "WORDING.json"
    if not path.exists():
        return
    terms = json.loads(path.read_text(encoding="utf-8")).get("terms", [])
    files = list(all_pages) + sorted(q for p in {q.parent for q in all_pages} for q in p.glob("media/*/*.js"))
    files += sorted((ROOT / "progress").rglob("*.md")) + sorted((ROOT / "docs" / "plans").glob("*.md"))
    for p in files:
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            for t in terms:
                if t["ja"] in line or rel(p) in t.get("later", []):
                    continue
                rest = line
                for other in t.get("except", []):
                    rest = rest.replace(other, "")
                for w in t.get("avoid", {}).get("ja", []):
                    if w in rest:
                        report("wording", f"{rel(p)}:{i}", f"{w!r} は {t['ja']!r} と書く（progress/WORDING.json）")


def main() -> int:
    symbols = check_notation()
    names = {s["name"] for s in symbols}
    lintable = [s for s in symbols if s["lint"]]
    all_pages = pages.walk()
    private = pages.private_pages()
    check_toc(all_pages, private)
    check_headings(all_pages)

    texts, defs, drafts = {}, {}, []
    for p in all_pages:
        raw = p.read_text(encoding="utf-8")
        body, has_cell = pages.masked(pages.strip_front_matter(raw))
        texts[p] = body
        if re.search(r"^draft:\s*true\s*$", raw.split("\n---", 1)[0], re.M):
            drafts.append(rel(p))
        elif "<!-- TODO" in raw:
            report("todo", rel(p), "下書きでないのに <!-- TODO が残っている")
        for lab in LABEL_DEF_RE.findall(body) + LABEL_CELL_RE.findall(raw):
            if lab in defs and defs[lab] != p:
                report("label", rel(p), f"{lab} は {rel(defs[lab])} にもある")
            defs[lab] = p
        if has_cell:
            frozen = ROOT / "_freeze" / rel(p)[:-4] / "execute-results" / "html.json"
            want = hashlib.md5(raw.encode("utf-8")).hexdigest()
            if not frozen.exists():
                report("freeze", rel(p), "_freeze/ が無い。./scripts/render.sh を打ってから _freeze/ もコミットする")
            else:
                result = json.loads(frozen.read_text(encoding="utf-8"))
                if result.get("hash") != want:
                    report("freeze", rel(p), "_freeze/ が古い。./scripts/render.sh を打ってから _freeze/ もコミットする")
                for err in stderr_of(result.get("result", {}).get("markdown", "")):
                    lines = err.strip().splitlines()
                    report("output", rel(p), f"セルが stderr を出し、ページにそのまま出る（{lines[0][:120]}"
                           + (f" ほか {len(lines) - 1} 行" if len(lines) > 1 else "") + "）。それを出したコードを直す。出力を隠して済ませない")
    if freeze_examples.is_stale():
        report("freeze", "examples/", "examples/ が変わった。./scripts/render.sh を打ち、_freeze/ もコミットする")

    for p, body in texts.items():
        r = rel(p)
        if not r.startswith("notation/"):
            for math, pos in math_spans(body):
                for s in lintable:
                    if s["tex"] in math:
                        report("raw", f"{r}:{line_of(body, pos)}", f"{s['tex']} は \\{s['name']} で書く（{s['meaning']}）")
                for cmd in set(CMD_RE.findall(math)):
                    if cmd in names or cmd in notation.RESERVED:
                        continue
                    near = [n for n in names if similar(cmd, n)]
                    if near:
                        report("macro", f"{r}:{line_of(body, pos)}", f"\\{cmd} は \\{near[0]} の書き違い？")
        for m in REF_RE.finditer(body):
            lab = m.group(1)
            where = f"{r}:{line_of(body, m.start())}"
            if lab not in defs:
                report("label", where, f"@{lab} の指す先が無い")
                continue
            target = rel(defs[lab])
            if target == r:
                continue
            if r not in private and target in private:
                report("xref", where, f"公開のページから非公開のページ（{target}）の @{lab} を指した")
            elif lab.startswith(("eq-", "fig-", "tbl-")):
                report("xref", where, f"@{lab} は {target} にある。別のページの式・図は直接指さず、それを含む定義・定理を指す")

    for p in all_pages:
        body = pages.strip_front_matter(p.read_text(encoding="utf-8"))
        for i, line in enumerate(body.splitlines(), 1):
            m = next((m for m in COLOR_RE.finditer(line) if not ROLE_REF_RE.match(line, m.end())), None)
            if m:
                report("color", f"{rel(p)}:{i}", f"色を直に書いた（{m.group(0).strip()}）。"
                       "色は役の名前で引く（Python の図は _theme.roles の R.main など。.claude/guides/page-figures.md）")
            m = LOOK_RE.search(line)
            if m:
                report("look", f"{rel(p)}:{i}", f"図の見た目をページで設定した（{m.group(0).strip()}）。"
                       "字体・rc はテーマ（.claude/scripts/theme_build.py）で決める（.claude/guides/page-figures.md）")

    graph = logic.read(all_pages)
    for page, line, msg in logic.problems(graph, private):
        report("logic", f"{page}:{line}", msg)
    public = {rel(p): p.read_text(encoding="utf-8") for p in all_pages if rel(p) not in private}
    for where, msg in terms.problems(public, list(graph["nodes"].values())):
        report("term", where, msg)

    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in pages.SKIP_DIRS and d != "_logic"]
        for f in filenames:
            q = Path(dirpath) / f
            if q.is_symlink():
                continue
            size = q.stat().st_size
            limit = VIDEO_MAX if q.suffix.lower() in VIDEO_EXT else FILE_MAX
            if size > limit:
                report("media", rel(q), f"{size / 2**20:.1f} MB（上限 {limit // 2**20} MB。.claude/guides/page-figures.md）")

    for msg in reading_paths.problems():
        report("path", reading_paths.WHERE, msg)

    words_file = ROOT / ".claude" / "private-words.txt"
    if words_file.exists():
        words = [w.strip() for w in words_file.read_text(encoding="utf-8").splitlines()
                 if w.strip() and not w.startswith("#")]
        for p in all_pages:
            if rel(p) in private:
                continue
            raw = p.read_text(encoding="utf-8")
            for w in words:
                if w in raw:
                    report("private", rel(p), f"公開しない語 {w!r} がある")

    check_wording(all_pages)
    bad, notes = page_graph.problems()
    for where, msg in bad:
        report("graph", where, msg)

    for line in problems:
        print(line)
    for where, msg in notes:
        print(f"（お知らせ）[graph] {where}: {msg}")
    note = f"（下書き {len(drafts)} ページ: {', '.join(drafts)}）" if drafts else ""
    priv = f"・非公開 {len(private)} ページ" if private else ""
    print(f"check: 問題 {len(problems)} 件、ページ {len(all_pages)} 個{priv}・主張 {len(graph['nodes'])} 個{note}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
