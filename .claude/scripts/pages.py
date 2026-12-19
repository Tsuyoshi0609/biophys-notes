"""ページを読む共通の処理（check.py・logic.py が使う）。Python 3.9 以上・標準ライブラリだけ。"""
from __future__ import annotations

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# docs/（材料）と progress/（進め方の文書）は、サイトのページを置く場所ではない（.claude/rules/layout.md）
SKIP_DIRS = {"_site", "_site-private", "_freeze", ".quarto", ".venv", ".git", "node_modules", "docs", "progress"}
FENCE_RE = re.compile(r"^(```+|~~~+)(.*)$")
CHAPTER_RE = re.compile(r"(?:-|part:)\s+([\w./-]+\.qmd)")
HIDDEN_RE = re.compile(r"\{[^}]*\.(?:claims|fold|proof|callout)[^}]*\}")   # 畳まれて出る囲み


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def walk() -> list:
    """Quarto が読みうるページ（_ や . で始まるファイル・フォルダを除く）。"""
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(("_", ".")) and d not in SKIP_DIRS)
        for f in sorted(filenames):
            if f.endswith(".qmd") and not f.startswith(("_", ".")):
                out.append(Path(dirpath) / f)
    return out


def chapters(config: str) -> list:
    """_quarto.yml・_quarto-private.yml の book.chapters に並ぶページ（無ければ []）。"""
    p = ROOT / config
    if not p.exists():
        return []
    text = p.read_text(encoding="utf-8")
    i = text.find("\n  chapters:")
    if i == -1:
        return []
    block = []
    for line in text[i + 1:].split("\n")[1:]:
        if line.strip() and not line.startswith("    "):
            break
        block.append(line)
    return CHAPTER_RE.findall("\n".join(block))


def private_pages() -> set:
    return set(chapters("_quarto-private.yml"))


def strip_front_matter(text: str) -> str:
    """頭（--- … ---）を空行にする（行の番号は保つ）。"""
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            return "\n" * text[:end + 4].count("\n") + text[end + 4:]
    return text


def masked(text: str) -> tuple:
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


def flow(text: str) -> str:
    """読む流れに出る文章。コード・見出し・畳まれて出るもの（.claims・.fold・.proof・答え）を空行にする（行の番号は保つ）。"""
    out, hidden = [], []
    for line in masked(strip_front_matter(text))[0].split("\n"):
        s = line.strip()
        if s.startswith(":::"):
            if s.strip(":").strip():
                hidden.append(bool(HIDDEN_RE.search(s)))
            elif hidden:
                hidden.pop()
            out.append("")
        else:
            out.append("" if any(hidden) or re.match(r"#{1,6}\s", s) else line)
    return "\n".join(out)


def title_of(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    m = re.search(r'^title:\s*"?(.*?)"?\s*$', text.split("\n---", 1)[0], re.M) if text.startswith("---") else None
    if m:
        return m.group(1)
    m = re.search(r"^#\s+(.+?)(?:\s*\{[^}]*\})?\s*$", strip_front_matter(text), re.M)
    return m.group(1) if m else path.stem
