"""図のセルが、色を値でなく役の名前で引くための表（.claude/rules/style.md の「色の役」）。

    from _theme.roles import R
    ax.plot(x, y, color=R.main)        # 話の主役の量
    ax.bar(x, h, color=R.sub)          # 主役と対になる量
    ax.imshow(a, cmap=R.cmap)          # 地から主色への連続の色
    ax.add_patch(Rectangle(..., facecolor=R.tint("main"), edgecolor=R["main"]))   # 役を名前の文字で選ぶ・淡い地

値は _theme/light.scss にだけある（図は PNG を 1 枚だけ作るので、明るい地の値）。ここは読むだけで、値を書かない。
check.py の color は、色の引数の値が R. か R[ で始まるときだけ通す。
"""
from __future__ import annotations

import re
from pathlib import Path

_SCSS = Path(__file__).with_name("light.scss")
_NAMES = {  # 役の名前 → light.scss の変数
    "back": "$body-bg", "text": "$body-color", "muted": "$text-muted", "surface": "$surface", "rule": "$rule",
    "main": "$main", "main_soft": "$main-soft", "sub": "$sub", "accent": "$accent",
}
_DATA = ("$main", "$sub", "$data-3", "$data-4", "$data-5")


def read(path: Path = _SCSS) -> dict:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*(\$[\w-]+)\s*:\s*(#[0-9a-fA-F]{6})\s*;", line)
        if m:
            out[m.group(1)] = m.group(2).lower()
    return out


class _Roles:
    def __init__(self, scss: dict):
        for name, var in _NAMES.items():
            setattr(self, name, scss[var])
        self.data = [scss[v] for v in _DATA]   # 種類を並べて比べるときの色（1 つめは主色、2 つめはサブ）

    def __getitem__(self, name: str) -> str:
        """役を名前の文字で選ぶ（図の部品を描く関数に、役の名前を渡すとき）"""
        return getattr(self, name)

    def tint(self, name: str, amount: float = 0.14) -> str:
        """役の色を背景に amount だけ混ぜた淡い地（枠の中を、役の色で薄く塗るとき）"""
        a, b = self[name].lstrip("#"), self.back.lstrip("#")
        mix = [round(int(b[i:i + 2], 16) * (1 - amount) + int(a[i:i + 2], 16) * amount) for i in (0, 2, 4)]
        return "#" + "".join(f"{v:02x}" for v in mix)

    @property
    def cmap(self):
        """地（背景）から主色への連続の色。量の大小を 1 つの色の濃さで見せるときに使う"""
        from matplotlib.colors import LinearSegmentedColormap
        return LinearSegmentedColormap.from_list("main", [self.back, self.main])


R = _Roles(read())
