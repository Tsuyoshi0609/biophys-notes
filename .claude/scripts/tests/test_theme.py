"""書いていない色が、テーマの役から決まるかのテスト。ライブラリが既定で塗る色も、テーマの役から決まること（.claude/guides/page-figures.md）。"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPTS = REPO / ".claude" / "scripts"
# リンクの役の変数。リンクの色（$link）を受け取ってよいのはこれだけ
LINK_ROLES = {"$link-color", "$link-hover-color", "$navbar-hl", "$sidebar-hl", "$toc-color"}


def scss_vars(path: Path) -> dict:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*(\$[\w-]+)\s*:\s*([^;]+);", line)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


class ThemeTest(unittest.TestCase):
    def test_only_link_roles_take_the_link_color(self):
        # $primary などはライブラリが既定の差し色に使う。そこにリンクの色を入れると、リンクでない部品が青くなる
        mapped = {k for k, v in scss_vars(REPO / "_theme" / "common.scss").items() if v == "$link"}
        self.assertEqual(mapped - LINK_ROLES, set())

    def test_matplotlib_defaults_come_from_the_theme(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(SCRIPTS, tmp / ".claude" / "scripts", ignore=shutil.ignore_patterns("tests", "__pycache__"))
            shutil.copytree(REPO / "_theme", tmp / "_theme")
            r = subprocess.run([sys.executable, str(tmp / ".claude" / "scripts" / "theme_build.py")], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((tmp / "matplotlibrc").is_file())
            light = scss_vars(REPO / "_theme" / "light.scss")
            # セルは根から動く（_quarto.yml の execute-dir: project）。根の matplotlibrc が読まれることを、根から動かして確かめる
            code = ("import matplotlib as m; r = m.rcParams; "
                    "print(*r['axes.prop_cycle'].by_key()['color'], r['text.color'], r['axes.edgecolor'], sep='\\n')")
            r = subprocess.run([sys.executable, "-c", code], cwd=tmp, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            used = {c.lower().lstrip("#") for c in r.stdout.split()}
            roles = {light[k].lower().lstrip("#") for k in ("$body-color", "$text-muted", "$main-strong", "$sub-strong", "$data-3", "$data-4", "$data-5")}
            self.assertTrue(used <= roles, used - roles)
            self.assertNotIn(light["$link"].lower().lstrip("#"), used)
            # 図は白黒にしない: 色を言わない系列が、メインの線の色から順に種類の色で描かれる
            self.assertEqual(r.stdout.split()[0].lower().lstrip("#"), light["$main-strong"].lower().lstrip("#"))
        finally:
            shutil.rmtree(tmp)

    def test_japanese_text_draws_without_warnings(self):
        # 図の日本語は、テーマから作る matplotlibrc の字体だけで描け、警告を出さない（警告はセルの出力としてページに出る）
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(SCRIPTS, tmp / ".claude" / "scripts", ignore=shutil.ignore_patterns("tests", "__pycache__"))
            shutil.copytree(REPO / "_theme", tmp / "_theme")
            subprocess.run([sys.executable, str(tmp / ".claude" / "scripts" / "theme_build.py")], check=True, capture_output=True)
            code = ("import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt\n"
                    "from matplotlib import font_manager as fm\n"
                    "fig, ax = plt.subplots(); ax.text(0.5, 0.5, '確率ベクトル $p$'); fig.canvas.draw()\n"
                    "print(fm.findfont(fm.FontProperties(family=['sans-serif'])))")
            r = subprocess.run([sys.executable, "-W", "always", "-c", code], cwd=tmp, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stderr.strip(), "", "図の日本語が警告を出した（この機械に日本語の字体が無い？）")
            self.assertNotIn("DejaVu", r.stdout, "日本語の字体が見つからず、既定の字体に落ちた")
        finally:
            shutil.rmtree(tmp)


class PaletteTest(unittest.TestCase):
    """色の役（.claude/guides/page-figures.md の「色」）が、両方の地で揃い、互いに見分けられること。"""

    ROLES = ("$body-bg", "$body-color", "$text-muted", "$surface", "$rule", "$link", "$main", "$main-strong", "$main-soft",
             "$sub", "$sub-strong", "$accent", "$accent-strong", "$on-role", "$data-3", "$data-4", "$data-5")
    FILLS = ("$main", "$sub", "$accent")                      # 面に使う役の色
    LINES = ("$main-strong", "$sub-strong", "$accent-strong", "$data-3", "$data-4", "$data-5")   # 線・輪郭・種類の色

    @staticmethod
    def contrast(a, b):
        def lum(h):
            h = h.lstrip("#")
            c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
            return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        hi, lo = sorted((lum(a), lum(b)), reverse=True)
        return (hi + 0.05) / (lo + 0.05)

    @staticmethod
    def lab(h):
        h = h.lstrip("#")
        rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        x = (0.4124 * lin[0] + 0.3576 * lin[1] + 0.1805 * lin[2]) / 0.95047
        y = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
        z = (0.0193 * lin[0] + 0.1192 * lin[1] + 0.9505 * lin[2]) / 1.08883
        f = [v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116 for v in (x, y, z)]
        return (116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2]))

    def test_both_themes_define_every_role(self):
        for name in ("light.scss", "dark.scss"):
            v = scss_vars(REPO / "_theme" / name)
            self.assertEqual([k for k in self.ROLES if k not in v], [], name)

    def test_data_colors_and_link_are_distinguishable(self):
        # 同じ色は同じ意味: 役の面の色どうし、線の色どうしとリンクの色が、見て取り違えない距離（Lab の ΔE 12 以上）にある
        import math
        for name in ("light.scss", "dark.scss"):
            v = scss_vars(REPO / "_theme" / name)
            for keys in (self.FILLS, self.LINES + ("$link",)):
                for i, a in enumerate(keys):
                    for b in keys[i + 1:]:
                        d = math.dist(self.lab(v[a]), self.lab(v[b]))
                        self.assertGreaterEqual(d, 12, f"{name}: {a} と {b} が近い（ΔE {d:.1f}）")

    def test_fill_and_its_line_color_are_distinguishable(self):
        # 縁取りと濃淡（w-shade）は、役の色と濃い版の差で見せる。どちらの地でも見分けられること
        import math
        for name in ("light.scss", "dark.scss"):
            v = scss_vars(REPO / "_theme" / name)
            for k in self.FILLS:
                d = math.dist(self.lab(v[k]), self.lab(v[k + "-strong"]))
                self.assertGreaterEqual(d, 12, f"{name}: {k} と濃い版が近い（ΔE {d:.1f}）")

    def test_lines_marks_and_text_stand_out_from_their_ground(self):
        # 淡い役の色は面にだけ使う。線・輪郭は地に対して明るさの比 3 以上、リンクの文字と、役の面の上の文字は 4.5 以上
        for name in ("light.scss", "dark.scss"):
            v = scss_vars(REPO / "_theme" / name)
            for k in self.LINES:
                self.assertGreaterEqual(self.contrast(v[k], v["$body-bg"]), 3, f"{name}: {k} の線が地に埋もれる")
            self.assertGreaterEqual(self.contrast(v["$link"], v["$body-bg"]), 4.5, f"{name}: リンクの文字が読みにくい")
            for k in self.FILLS:
                self.assertGreaterEqual(self.contrast(v["$on-role"], v[k]), 4.5, f"{name}: {k} の上の文字が読みにくい")

    def test_roles_module_reads_the_theme(self):
        sys.path.insert(0, str(REPO))
        try:
            from _theme.roles import R
        finally:
            sys.path.pop(0)
        light = scss_vars(REPO / "_theme" / "light.scss")
        self.assertEqual(R.main, light["$main"].lower())
        self.assertEqual(R.data[:2], [light["$main-strong"].lower(), light["$sub-strong"].lower()])
        self.assertEqual([R.line("main"), R.line("text")], [light["$main-strong"].lower(), light["$body-color"].lower()])


if __name__ == "__main__":
    unittest.main()