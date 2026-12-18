"""色の出どころのテスト。ライブラリが既定で塗る色も、テーマの役から決まること（.claude/rules/style.md）。"""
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
            used = {c.lower() for c in r.stdout.split()}
            roles = {light[k].lower() for k in ("$body-color", "$text-muted")}
            self.assertTrue(used <= roles, used - roles)
            self.assertNotIn(light["$link"].lower(), used)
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


if __name__ == "__main__":
    unittest.main()
