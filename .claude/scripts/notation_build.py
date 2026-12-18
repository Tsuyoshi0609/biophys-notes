"""notation/notation.toml から、文字のマクロと文字の表を作る。

    .venv/bin/python .claude/scripts/notation_build.py           # 作り直す
    .venv/bin/python .claude/scripts/notation_build.py --check   # 作り直しが要るかだけ見る（要れば終了コード 1）

作るもの（手で直さない）:
    _macros.html        サイトの MathJax のマクロ（_quarto.yml の include-in-header）
    _macros.tex         PDF・スライドの LaTeX のマクロ
    notation/_table.md  文字の表のページ（notation/index.qmd が include する）
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import notation  # noqa: E402

ROOT = notation.ROOT
HEADER = "notation_build.py が notation/notation.toml から作る。手で直さない"


def build_html(symbols: list[dict]) -> str:
    macros = {s["name"]: ([s["tex"], s["args"]] if s["args"] else s["tex"]) for s in symbols}
    body = json.dumps(macros, ensure_ascii=False, indent=4)
    return (
        f"<!-- {HEADER} -->\n<script>\n"
        "window.MathJax = window.MathJax || {};\n"
        f"window.MathJax.tex = Object.assign(window.MathJax.tex || {{}}, {{macros: {body}}});\n"
        "</script>\n"
    )


def build_tex(symbols: list[dict]) -> str:
    lines = [f"% {HEADER}"]
    for s in symbols:
        n = f"[{s['args']}]" if s["args"] else ""
        lines.append(f"\\newcommand{{\\{s['name']}}}{n}{{{s['tex']}}}")
    return "\n".join(lines) + "\n"


def cell(text: str) -> str:
    return text.replace("|", "\\|")


def build_table(domains: dict, symbols: list[dict]) -> str:
    out = [f"<!-- {HEADER} -->", ""]
    for key, label in domains.items():
        rows = [s for s in symbols if s["domain"] == key]
        if not rows:
            continue
        out += [f"## {label}", "", "| 文字 | 書き方 | 意味 | 補足 |", "|:-:|---|---|---|"]
        for s in rows:
            call = notation.example_call(s)
            out.append(f"| ${call}$ | `{call}` | {cell(s['meaning'])} | {cell(s['note'])} |")
        out.append("")
    return "\n".join(out)


def outputs() -> dict[Path, str]:
    domains, symbols = notation.load()
    return {
        ROOT / "_macros.html": build_html(symbols),
        ROOT / "_macros.tex": build_tex(symbols),
        ROOT / "notation" / "_table.md": build_table(domains, symbols),
    }


def stale() -> list[str]:
    """作り直しが要るファイル（ROOT からの相対パス）。"""
    return [str(p.relative_to(ROOT)) for p, text in outputs().items()
            if not p.exists() or p.read_text(encoding="utf-8") != text]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    try:
        files = outputs()
    except ValueError as e:
        print(f"notation.toml の誤り:\n{e}", file=sys.stderr)
        return 1
    if args.check:
        bad = stale()
        for b in bad:
            print(f"古い: {b}（notation_build.py を打つ）")
        return 1 if bad else 0
    for p, text in files.items():
        p.write_text(text, encoding="utf-8")
        print(f"書いた: {p.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
