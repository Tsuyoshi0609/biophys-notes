"""テーマの色の役から、ライブラリの既定の色を作る（_quarto.yml の pre-render が render の前に打つ）。Python 3.9 以上・標準ライブラリだけ。

    python3 .claude/scripts/theme_build.py

書くもの: matplotlibrc（根。git で追わない）
  Python の図（matplotlib）の既定の色。セルは根で動く（_quarto.yml の execute-dir: project）ので、
  図のコードが色を書かなければ、どのページの図もテーマの役の色で描かれる。
  図は PNG を 1 枚だけ作るので、明るい地の役（_theme/light.scss）から作る。
  色を何も言わない系列は、種類の色（主色・サブ・種類の色 3〜5）と線の形の組で描かれる（色だけに頼らず、形でも分かれる）。
  役を名前で選ぶときは、セルが _theme/roles.py の R を使う。
  図の字体も、ここで 1 回だけ決める（日本語の字体を font.sans-serif に並べる。下の FONTS）。
色の値はテーマにだけ書く（.claude/guides/page-figures.md）。ここは役 → ライブラリの設定の対応だけを持つ。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIGHT = ROOT / "_theme" / "light.scss"
OUT = ROOT / "matplotlibrc"
ROLES = ("$body-bg", "$body-color", "$text-muted", "$rule")
DATA = ("$main-strong", "$sub-strong", "$data-3", "$data-4", "$data-5")   # 種類の色の順（線に使える濃さ。_theme/roles.py の R.data と同じ）
LINES = ("-", "--", ":", "-.", "(0, (5, 1))")
# 図の字体。日本語の字を持つ字体を、よく入っている順に並べ、最後に matplotlib の既定を置く。
# font.sans-serif の並びは、入っていない字体を黙って飛ばす（font.family に並べると、無い字体ごとに警告がセルの出力に出る）。
# 機械に 1 つも入っていなければ日本語の字が欠け、その警告を check.py の output が拾う
FONTS = ("Hiragino Sans", "Hiragino Kaku Gothic ProN", "Noto Sans CJK JP", "Noto Sans JP",
         "Yu Gothic", "IPAexGothic", "IPAGothic", "DejaVu Sans")


def theme(path: Path) -> dict:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*(\$[\w-]+)\s*:\s*(#[0-9a-fA-F]{6})\s*;", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def matplotlibrc(t: dict) -> str:
    hexa = {k: t[k].lstrip("#").lower() for k in ROLES + DATA}   # matplotlibrc では # が注釈になるので外す
    ink, muted, rule, bg = hexa["$body-color"], hexa["$text-muted"], hexa["$rule"], hexa["$body-bg"]
    colors = ", ".join(f"'{hexa[k]}'" for k in DATA)
    lines = ", ".join(f"'{x}'" if not x.startswith("(") else x for x in LINES)
    return "\n".join([
        "# theme_build.py が _theme/light.scss から作る。手で直さない（.claude/guides/page-figures.md）",
        "# 系列は種類の色と線の形の組で分ける（色だけに頼らない）",
        f"axes.prop_cycle: cycler('color', [{colors}]) + cycler('linestyle', [{lines}])",
        f"text.color: {ink}",
        f"axes.labelcolor: {ink}",
        f"xtick.color: {ink}",
        f"ytick.color: {ink}",
        f"axes.edgecolor: {muted}",
        f"grid.color: {rule}",
        f"figure.facecolor: {bg}",
        f"axes.facecolor: {bg}",
        f"savefig.facecolor: {bg}",
        "image.cmap: Greens",   # 名前のある色の並びで主色に近いもの。主色そのものの並びは R.cmap
        "font.family: sans-serif",
        "font.sans-serif: " + ", ".join(FONTS),
        "",
    ])


def main() -> int:
    t = theme(LIGHT)
    missing = [r for r in ROLES if r not in t]
    if missing:
        print(f"theme_build: {LIGHT.relative_to(ROOT)} に役 {', '.join(missing)} の色が無い", file=sys.stderr)
        return 1
    text = matplotlibrc(t)
    if not OUT.is_file() or OUT.read_text(encoding="utf-8") != text:
        OUT.write_text(text, encoding="utf-8")
    print(f"theme_build: {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
