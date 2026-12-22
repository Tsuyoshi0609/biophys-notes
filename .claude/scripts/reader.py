"""ページを、文脈を持たない読み手に読ませる前と後に使う道具（読ませ方はスキル lesson-review、決まりは .claude/guides/page-writing.md・.claude/rules/reader.md・wording.md）。

    .venv/bin/python .claude/scripts/reader.py lines <部>/<名前>.qmd [--out <ファイル>]
        本文を 1 行 1 文にして書き出し（既定は docs/lessons/<名前>.lines.txt）、2 つの意味に読めないかを見る言葉と、何から求めたかを見る数の候補を出す。
        書いた人が見るためのもの。見た目が消えるので、読み手にはこれでなく page_images.mjs の画像を渡す。
        セルの数が入った本文（_freeze/）を使うので、先に ./scripts/render.sh を打つ。畳まれて出るもの（.claims・.fold・.proof・答え）は入れない。
        呼び名を決めているのに用語の印（[**用語**]{.term}）の無い言葉も並べる
    .venv/bin/python .claude/scripts/reader.py size <部>/<名前>.qmd --against <前の版の qmd>
        読む人の目に入る字数（式・畳まれて出るもの・セルを除く）と別行の式の数を、節ごとに、前の版と並べる。合否は出さない。
        長さは読む人全員が払う代価なので、増えた所ごとに何を得たかを言うために見る（.claude/guides/page-writing.md）
    .venv/bin/python .claude/scripts/reader.py done <部>/<名前>.qmd
        読み手が挙げた所を直し、今の文章を読ませ終えたことを .claude/reader.json に記録する。
        ほかのページへのリンクを足した・外しただけなら、読む文章は同じなので、記録はそのまま使える
    .venv/bin/python .claude/scripts/reader.py gate [--base origin/main]
        公開済みの文章から変わったのに、今の文章を読ませた記録が無いページがあれば 1 で終わる（.githooks/pre-push が打つ）。下書きは見ない

記録が言えるのは「この文章を読ませた」ことだけで、読み手の指摘をどう直したかは言えない。
Python 3.9 以上・標準ライブラリだけ。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pages  # noqa: E402
import terms  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / ".claude" / "reader.json"
PAGE_LINK = re.compile(r"(?<!!)\[([^\]\n]+)\]\([^)\s]*\.qmd[^)\s]*\)")
NUMBER = re.compile(r"(?<![\d.])(?:\d+\.\d+|\d{2,})(?![\d.])")
ANSWER = re.compile(r"=\s*&?\s*(?:\\class\{[^}]*\}\{)?((?:\\left)?\([^()]*\)|[\d.]+(?![\d.]))(?!\s*\\cdot)")
RUN = re.compile(r"[一-龥々]+|[ァ-ヶー]+")
ALONE = re.compile(r"(?:[一-龥々]+|[ァ-ヶー]+)(?=[はがをにでともへの、。」）・ ]|$)")   # 送り仮名の付く語幹（動詞・形容詞）を除く


def macros() -> dict:
    """_macros.tex の \\newcommand を、名前 → (引数の数, 中身) で返す。"""
    p = ROOT / "_macros.tex"
    found = re.findall(r"\\(?:newcommand|renewcommand|providecommand)\{\\(\w+)\}(?:\[(\d)\])?\{(.*)\}\s*(?:%.*)?$",
                       p.read_text(encoding="utf-8") if p.exists() else "", re.M)
    return {name: (int(k or 0), body) for name, k, body in found}


def expand(tex: str, table: dict) -> str:
    """文字のマクロを、ページに見える文字に戻す。"""
    for _ in range(3):
        for name, (k, body) in table.items():
            pat = re.compile(r"\\" + name + r"(?![A-Za-z])" + r"\{([^{}]*)\}" * k)
            tex = pat.sub(lambda m, b=body: re.sub(r"#(\d)", lambda a: m.group(int(a.group(1))), b), tex)
    return tex


def sentences(s: str) -> list:
    """「。」で分ける。閉じの ** と括弧は、前の文に付ける。"""
    out = []
    for part in re.findall(r"[^。]*。|[^。]+$", s):
        if out and out[-1].count("**") % 2 and part.startswith("**"):
            out[-1], part = out[-1] + "**", part[2:]
        shut = re.match(r"[」）]*", part).group(0) if out else ""
        if shut:
            out[-1], part = out[-1] + shut, part[len(shut):]
        if part.strip():
            out.append(part.strip())
    return out


def lines(text: str) -> list:
    """本文を 1 文ずつに分ける。見出し・式・表・図の説明には、何かを頭に書く。"""
    if text.startswith("---\n"):
        title = re.search(r'^title:\s*"?(.*?)"?\s*$', text, re.M)
        out = [f"（題）{title.group(1)}"] if title else []
        text = text[text.find("\n---", 4) + 4:]
    else:
        out = []
    text = terms.expand(re.sub(r"<!--.*?-->", "", text, flags=re.S))
    text = re.sub(r"^\$\$(.*?)\$\$[^\n]*$", lambda m: "（式）" + " ".join(m.group(1).split()), text, flags=re.S | re.M)
    fence, hidden, buf = None, [], []

    def flush() -> None:
        if buf:
            out.extend(sentences(" ".join(buf)))
            buf.clear()

    for raw in text.split("\n"):
        s = raw.strip()
        mark = re.match(r"(```+|~~~+)", s)
        if fence:
            if s.startswith(fence) and not s.strip("`~"):
                fence = None
            continue
        if mark:
            flush()
            fence = mark.group(1)
            continue
        if s.startswith(":::"):
            flush()
            if s.strip(":").strip():
                shut = bool(pages.HIDDEN_RE.search(s))
                name = re.search(r'title="([^"]*)"', s)
                if shut and not any(hidden):
                    out.append("（畳まれている）" + (name.group(1) if name else "答え" if "callout" in s else "定義と証明"))
                for part, tag in ((".check", "（確かめの問い）"), (".result", "（この節の結果）")):
                    if part in s and not any(hidden):
                        out.append(tag)
                hidden.append(shut)
            elif hidden:
                hidden.pop()
            continue
        if any(hidden):
            continue
        picture = re.match(r"!\[(.*)\]\([^)]*\)", s)
        if not s:
            flush()
        elif s.startswith("#"):
            flush()
            out.append("（見出し）" + re.sub(r"\s*\{[^}]*\}\s*$", "", s.lstrip("# ")))
        elif picture:
            flush()
            out.append("（図）")
            out.extend("（図の説明）" + x for x in re.findall(r"[^。]+。?", picture.group(1)))
        elif s.startswith("|"):
            flush()
            if not re.fullmatch(r"[|:\- ]+", s):
                out.append("（表）" + s)
        elif s.startswith("（式）"):
            flush()
            out.append(s)
        elif re.match(r"([-*]|\d+\.)\s", s):
            flush()
            buf.append(s)
        else:
            buf.append(s)
    flush()
    return out


def words(text: list) -> list:
    """別の用語の一部にもなっている短い言葉（2 字まで）。2 つの意味に読めないかは、読み手が判断する。"""
    plain = [re.sub(r"\$[^$]*\$", " ", s) for s in text if not s.startswith("（式）")]
    plain = [re.sub(r"^（(題|見出し|図|図の説明|表|畳まれている)）", "", s) for s in plain]
    runs, alone = {r for s in plain for r in RUN.findall(s)}, Counter(r for s in plain for r in ALONE.findall(s))
    out = []
    for w, k in alone.most_common():
        inside = sorted(v for v in runs if v != w and (v.startswith(w) or v.endswith(w)))
        if len(w) <= 2 and k >= 2 and inside:
            out.append((w, k, inside))
    return out


def numbers(text: list) -> list:
    """式の答えとして見せる前に（または、見せないまま）現れる数。例として決めた値も入るので、どちらかは書く側が見る。"""
    seen, answered, out = set(), set(), []
    for i, s in enumerate(text, 1):
        for a in ANSWER.findall(s):
            answered.update(NUMBER.findall(a))
        for v in NUMBER.findall(s):
            if v not in seen | answered:
                out.append((v, i, s))
            seen.add(v)
    return out


def size(text: str) -> list:
    """節ごとの (見出し, 字数, 別行の式の数)。セルの数に左右されないように、render の前の qmd で数える。"""
    out = [["（冒頭）", 0, 0]]
    text = re.sub(r"^[ \t]*(\$\$.*?\$\$[^\n]*|`\{python\}[^`]*`[ \t]*)$", "（式）", text, flags=re.S | re.M)   # 番号の中の、字下げした式も
    for s in lines(text):
        s = re.sub(r"`\{python\}[^`]*`", "0", s)
        if s.startswith("（見出し）"):
            out.append([s[len("（見出し）"):], 0, 0])
        elif s.startswith("（式）"):
            out[-1][2] += 1
        else:
            s = re.sub(r"^(（(題|図|図の説明|表|畳まれている|確かめの問い|この節の結果)）|([-*]|\d+\.)\s)", "", s)
            s = re.sub(r"\$[^$]*\$", "x", re.sub(r"\]\([^)]*\)|\{[.#][^}]*\}|[\[\]*|]", "", s))
            out[-1][1] += len(re.sub(r"\s", "", s))
    return [tuple(x) for x in out]


def grown(now: list, before: list) -> list:
    """今の版の節の順に、(見出し, 前の字数, 今の字数, 前の式, 今の式)。前の版にだけある節は終わりに置く。無い側は None。"""
    old, new = {h: (c, e) for h, c, e in before}, {h: (c, e) for h, c, e in now}
    none = (None, None)
    return [(h, old.get(h, none)[0], new.get(h, none)[0], old.get(h, none)[1], new.get(h, none)[1]) for h in [*new, *(h for h in old if h not in new)]]


def unlinked(text: str) -> str:
    """ほかのページへのリンクを外し、文字だけを残す。"""
    return PAGE_LINK.sub(r"\1", text)


def digest(text: str) -> str:
    """読む文章の指紋。リンクの有無では変わらない。"""
    return hashlib.sha256("\n".join(lines(unlinked(text))).encode()).hexdigest()[:16]


def record() -> dict:
    return json.loads(RECORD.read_text(encoding="utf-8")) if RECORD.exists() else {}


def rendered(page: Path) -> str:
    """セルの数が入った本文。セルの無いページは、ページそのもの。"""
    frozen = ROOT / "_freeze" / page.relative_to(ROOT).with_suffix("") / "execute-results" / "html.json"
    return json.loads(frozen.read_text(encoding="utf-8"))["result"]["markdown"] if frozen.exists() else page.read_text(encoding="utf-8")


def gate(base: str) -> list:
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
    known, bad = record(), []
    changed = git("diff", "--name-only", base, "--", "*.qmd")
    if changed.returncode:
        raise SystemExit(f"reader: {base} と比べられない: {changed.stderr.strip()}")
    for name in changed.stdout.split():
        page = ROOT / name
        if not page.exists():
            continue
        now = page.read_text(encoding="utf-8")
        if re.search(r"^draft:\s*true", now.split("\n---", 1)[0], re.M):
            continue
        before = git("show", f"{base}:{name}")
        if (before.returncode or digest(before.stdout) != digest(now)) and known.get(name) != digest(now):
            bad.append(name)
    return bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("lines", "size", "done"):
        q = sub.add_parser(c)
        q.add_argument("page")
        if c == "lines":
            q.add_argument("--out")
        if c == "size":
            q.add_argument("--against", required=True)
    sub.add_parser("gate").add_argument("--base", default="origin/main")
    a = ap.parse_args(argv)
    if a.cmd == "gate":
        bad = gate(a.base)
        for name in bad:
            print(f"[reader] {name}: 今の文章を、文脈を持たない読み手に読ませた記録が無い（スキル lesson-review）")
        return 1 if bad else 0
    page = (ROOT / a.page).resolve()
    if not page.is_file():
        raise SystemExit(f"{a.page} が無い")
    if a.cmd == "done":
        RECORD.write_text(json.dumps({**record(), a.page: digest(page.read_text(encoding="utf-8"))}, indent=4, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        print(f"記録した: {a.page}")
        return 0
    if a.cmd == "size":
        rows = grown(size(page.read_text(encoding="utf-8")), size(Path(a.against).read_text(encoding="utf-8")))
        show = lambda b, n: f"{'無し' if b is None else b} → {'無し' if n is None else n}（{(n or 0) - (b or 0):+d}）"
        for h, cb, cn, eb, en in [("全体", *(sum(r[i] or 0 for r in rows) for i in (1, 2, 3, 4))), *rows]:
            print(f"{h}: 字 {show(cb, cn)}・式 {show(eb, en)}")
        return 0
    table = macros()
    text = [re.sub(r"\$[^$]*\$|^（式）.*", lambda m: expand(m.group(0), table), s) for s in lines(rendered(page))]
    out = Path(a.out) if a.out else ROOT / "docs" / "lessons" / f"{page.stem}.lines.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n", encoding="utf-8")
    print(f"{out}（{len(text)} 行）")
    print("2 つの意味に読めないかを見る言葉（回数、これを含む別の用語）:")
    for w, k, inside in words(text):
        print(f"  {w}（{k}）: {'、'.join(inside)}")
    print("呼び名を決めているのに、用語の印が無い言葉（行）。分野の用語なら、辞書（progress/WORDING.json）に足して印を付ける（.claude/guides/page-format.md）:")
    for i, w in terms.unmarked(text):
        print(f"  {w}（{i}）")
    print("答えとして出す式より前に現れる数（行、その文）。決めた値か、計算した値か、何から求めたかを読む人に見せたかを見る:")
    for v, i, s in numbers(text):
        print(f"  {v}（{i}）: {s[:70]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
