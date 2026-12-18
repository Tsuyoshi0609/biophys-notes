"""サイトの決まりを確かめる。問題があれば並べて終了コード 1。

    .venv/bin/python .claude/scripts/check.py

確かめること（決まりは .claude/rules/）:
  notation   notation.toml が正しく、_macros.html・_macros.tex・notation/_table.md が最新
  raw        表にある量を、マクロでなく文字そのもので書いた（\\mathcal{H} → \\Ham）
  macro      表のマクロの書き違い（\\ham → \\Ham）
  toc        ページと _quarto.yml の book.chapters がずれている
  label      ラベルの重複・指す先の無い参照
  xref       別のページの式・図を、そのページへのリンク無しで指した
  freeze     コードのセルのあるページの _freeze/ が古い（render.sh を打つ）
  media      大きすぎるファイル（動画 20 MB・ほか 50 MB まで）
  private    .claude/private-words.txt（git で追わない）の語が本文にある
  todo       下書きでないページに <!-- TODO が残っている
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import notation  # noqa: E402
import notation_build  # noqa: E402

ROOT = notation.ROOT
SKIP_DIRS = {"_site", "_freeze", ".quarto", ".venv", ".git", "node_modules"}
VIDEO_EXT = {".mp4", ".webm", ".mov", ".m4v"}
VIDEO_MAX = 20 * 2**20
FILE_MAX = 50 * 2**20
LABEL_KINDS = "eq|fig|tbl|sec|thm|lem|def|exm|exr"
LABEL_DEF_RE = re.compile(r"\{#((?:%s)-[\w-]+)" % LABEL_KINDS)
LABEL_CELL_RE = re.compile(r"^#\|\s*label:\s*((?:%s)-[\w-]+)" % LABEL_KINDS, re.M)
REF_RE = re.compile(r"(?<![\w@])-?@((?:%s)-[\w-]*\w)" % LABEL_KINDS)
FENCE_RE = re.compile(r"^(```+|~~~+)(.*)$")
CMD_RE = re.compile(r"\\([A-Za-z]+)")

problems: list[str] = []


def report(kind: str, where: str, msg: str) -> None:
    problems.append(f"[{kind}] {where}: {msg}")


def walk() -> list[Path]:
    """Quarto が読むページ（_ や . で始まるファイル・フォルダを除く）。"""
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(("_", ".")) and d not in SKIP_DIRS)
        for f in sorted(filenames):
            if f.endswith(".qmd") and not f.startswith(("_", ".")):
                out.append(Path(dirpath) / f)
    return out


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def masked(text: str) -> tuple[str, bool]:
    """コードの柵とインラインのコードを空白にした本文（行は保つ）と、実行するセルがあるか。"""
    lines = text.split("\n")
    out, fence, cell = [], None, False
    for line in lines:
        m = FENCE_RE.match(line.strip())
        if fence is None and m:
            fence = m.group(1)
            if re.match(r"\{(python|r|julia|ojs)\b", m.group(2).strip()):
                cell = True
            out.append("")
        elif fence is not None:
            if line.strip().startswith(fence) and not line.strip()[len(fence):].strip():
                fence = None
            out.append("")
        else:
            out.append(re.sub(r"`[^`\n]*`", lambda mm: " " * len(mm.group(0)), line))
    return "\n".join(out), cell


def strip_front_matter(text: str) -> str:
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            return "\n" * text[:end + 4].count("\n") + text[end + 4:]
    return text


def math_spans(text: str):
    """($ の中身, 始まりの位置) を返す。$$…$$ と $…$。"""
    for m in re.finditer(r"\$\$(.+?)\$\$", text, re.S):
        yield m.group(1), m.start()
    rest = re.sub(r"\$\$.+?\$\$", lambda m: " " * len(m.group(0)), text, flags=re.S)
    for m in re.finditer(r"(?<![\\$])\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\d)", rest):
        yield m.group(1), m.start()


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def paragraph(text: str, pos: int) -> str:
    start = text.rfind("\n\n", 0, pos)
    end = text.find("\n\n", pos)
    return text[start + 1 if start != -1 else 0: end if end != -1 else len(text)]


def check_notation() -> list[dict]:
    try:
        _, symbols = notation.load()
    except ValueError as e:
        for line in str(e).splitlines():
            report("notation", "notation/notation.toml", line)
        return []
    for b in notation_build.stale():
        report("notation", b, "古い。.venv/bin/python .claude/scripts/notation_build.py を打つ")
    return symbols


def check_toc(pages: list[Path]) -> set[str]:
    text = (ROOT / "_quarto.yml").read_text(encoding="utf-8")
    i = text.find("\n  chapters:")
    listed = []
    if i == -1:
        report("toc", "_quarto.yml", "book.chapters が無い")
    else:
        block = []
        for line in text[i + 1:].split("\n")[1:]:
            if line.strip() and not line.startswith("    "):
                break
            block.append(line)
        listed = re.findall(r"(?:-|part:)\s+([\w./-]+\.qmd)", "\n".join(block))
    have = {rel(p) for p in pages}
    for p in listed:
        if p not in have:
            report("toc", "_quarto.yml", f"{p} が無い")
    for p in sorted(have - set(listed)):
        report("toc", p, "_quarto.yml の book.chapters に無い（目次に出ない）")
    return set(listed)


def similar(a: str, b: str) -> bool:
    if a.lower() == b.lower():
        return True
    if min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    s, t = (a, b) if len(a) < len(b) else (b, a)
    return any(t[:k] + t[k + 1:] == s for k in range(len(t)))


def main() -> int:
    symbols = check_notation()
    names = {s["name"] for s in symbols}
    lintable = [s for s in symbols if s["lint"]]
    pages = walk()
    check_toc(pages)

    texts, defs, drafts = {}, {}, []
    for p in pages:
        raw = p.read_text(encoding="utf-8")
        body, has_cell = masked(strip_front_matter(raw))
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
            elif json.loads(frozen.read_text(encoding="utf-8")).get("hash") != want:
                report("freeze", rel(p), "_freeze/ が古い。./scripts/render.sh を打ってから _freeze/ もコミットする")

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
            elif defs[lab] != p:
                target = os.path.relpath(defs[lab], p.parent).replace(os.sep, "/")
                if f"]({target}" not in paragraph(body, m.start()):
                    report("xref", where, f"@{lab} は {rel(defs[lab])} にある。同じ段落に [ページ名]({target}) を添える")

    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and d != "_lessons"]
        for f in filenames:
            q = Path(dirpath) / f
            size = q.stat().st_size
            limit = VIDEO_MAX if q.suffix.lower() in VIDEO_EXT else FILE_MAX
            if size > limit:
                report("media", rel(q), f"{size / 2**20:.1f} MB（上限 {limit // 2**20} MB。.claude/rules/media.md）")

    words_file = ROOT / ".claude" / "private-words.txt"
    if words_file.exists():
        words = [w.strip() for w in words_file.read_text(encoding="utf-8").splitlines()
                 if w.strip() and not w.startswith("#")]
        for p in pages:
            raw = p.read_text(encoding="utf-8")
            for w in words:
                if w in raw:
                    report("private", rel(p), f"公開しない語 {w!r} がある")

    for line in problems:
        print(line)
    note = f"（下書き {len(drafts)} ページ: {', '.join(drafts)}）" if drafts else ""
    print(f"check: 問題 {len(problems)} 件、ページ {len(pages)} 個{note}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
