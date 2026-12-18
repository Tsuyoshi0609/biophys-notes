"""import_lesson.py と publish_page.py のテスト（作りものの learn-it のフォルダで通す）。"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_check import QUARTO, TOML, SCRIPTS  # noqa: E402

CORE = """# 詳細つり合い

## 1 文の答え
平衡では、どの 2 状態の間でも行きと帰りの流れが等しい。

## 要点
1. 流れは $\\Ham$ で決まる
2. 行きと帰りが等しい
3. 定常よりも強い条件である

## 絵
2 つの井戸の間を行き来する粒子。

## 例
$p_A k_{AB} = p_B k_{BA}$ を数で確かめる。

## 誤解
- 定常なら詳細つり合いが成り立つ、は誤り。

## 確かめの問い
1. 定常と詳細つり合いの違いは？
   答え: 定常は流れの和が 0、詳細つり合いは各対の流れが 0。
2. 3 状態で循環する流れは詳細つり合いか？
   答え: いいえ。
3. 二重井戸で $k_{AB}$ が大きいと $p_A$ は？
   答え: 小さくなる。
"""


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.site = self.tmp / "site"
        shutil.copytree(SCRIPTS, self.site / ".claude" / "scripts", ignore=shutil.ignore_patterns("tests", "__pycache__"))
        for path, text in {"_quarto.yml": QUARTO + "    - part: b/index.qmd\n", "notation/notation.toml": TOML,
                           "index.qmd": "# top\n", "notation/index.qmd": "# 文字\n",
                           "a/index.qmd": "# a\n\n- [one](one.qmd)\n", "a/one.qmd": "---\ntitle: one\ndraft: true\n---\n", "a/two.qmd": "---\ntitle: two\ndraft: true\n---\n",
                           "b/index.qmd": "# b\n"}.items():
            p = self.site / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        self.lesson = self.tmp / "2026-12-18-detailed-balance"
        self.lesson.mkdir()
        (self.lesson / "core.md").write_text(CORE, encoding="utf-8")
        (self.lesson / "index.html").write_text('<!doctype html><img src="parts/a.png"><script src="https://x/y.js"></script>', encoding="utf-8")
        (self.lesson / "parts").mkdir()
        (self.lesson / "parts" / "a.png").write_bytes(b"png")
        (self.lesson / "detailed-balance.mp4").write_bytes(b"mp4")
        (self.lesson / "detailed-balance.srt").write_text("1\n00:00:00,000 --> 00:00:02,500\nこんにちは\n", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_script(self, name: str, *args: str) -> tuple[int, dict]:
        r = subprocess.run([sys.executable, str(self.site / ".claude" / "scripts" / name), *args],
                           capture_output=True, text=True, cwd=self.site)
        return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])

    def test_import_then_publish(self):
        code, out = self.run_script("import_lesson.py", str(self.lesson), "--part", "a", "--after", "one")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["page"], "a/detailed-balance.qmd")
        page = (self.site / "a/detailed-balance.qmd").read_text(encoding="utf-8")
        self.assertIn("draft: true", page)
        self.assertIn('title: "詳細つり合い"', page)
        self.assertEqual(page.count('{.callout-tip collapse="true"}'), 3)
        self.assertIn("小さくなる。", page)
        self.assertIn('src="media/detailed-balance/index.html"', page)
        self.assertIn('src="media/detailed-balance.vtt"', page)
        self.assertTrue((self.site / "a/media/detailed-balance/parts/a.png").is_file())
        vtt = (self.site / "a/media/detailed-balance.vtt").read_text(encoding="utf-8")
        self.assertTrue(vtt.startswith("WEBVTT") and "00:00:02.500" in vtt)
        yml = (self.site / "_quarto.yml").read_text(encoding="utf-8").splitlines()
        i = yml.index("        - a/one.qmd")
        self.assertEqual(yml[i + 1], "        - a/detailed-balance.qmd")

        # 下書きのままなら check は通る（TODO は下書きでは問題にしない）
        subprocess.run([sys.executable, str(self.site / ".claude/scripts/notation_build.py")], capture_output=True)
        r = subprocess.run([sys.executable, str(self.site / ".claude/scripts/check.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)

        # TODO が残っていれば公開しない
        code, out = self.run_script("publish_page.py", "a/detailed-balance.qmd")
        self.assertEqual(code, 1)
        self.assertIn("TODO", out["error"])
        cleaned = "\n".join(l for l in page.splitlines() if "<!-- TODO" not in l)
        (self.site / "a/detailed-balance.qmd").write_text(cleaned, encoding="utf-8")
        # 材料の節（目標・結果・確かめの問いの無い ### ）が残っていれば公開しない
        code, out = self.run_script("publish_page.py", "a/detailed-balance.qmd")
        self.assertEqual(code, 1)
        self.assertIn("材料: 要点", out["error"])
        rewritten = re.sub(r"(?ms)^### 材料: .*?(?=^## )", "", cleaned)
        (self.site / "a/detailed-balance.qmd").write_text(rewritten, encoding="utf-8")
        code, out = self.run_script("publish_page.py", "a/detailed-balance.qmd")
        self.assertEqual(code, 0, out)
        self.assertNotIn("draft: true", (self.site / "a/detailed-balance.qmd").read_text(encoding="utf-8"))
        self.assertEqual((self.site / "a/index.qmd").read_text(encoding="utf-8"), "# a\n\n- [one](one.qmd)\n")  # 入口は触らない

    def test_part_without_chapters_and_refusals(self):
        code, out = self.run_script("import_lesson.py", str(self.lesson), "--part", "b")
        self.assertEqual(code, 0, out)
        yml = (self.site / "_quarto.yml").read_text(encoding="utf-8")
        self.assertIn("    - part: b/index.qmd\n      chapters:\n        - b/detailed-balance.qmd", yml)
        code, out = self.run_script("import_lesson.py", str(self.lesson), "--part", "b")
        self.assertEqual(code, 1)
        self.assertIn("既にある", out["error"])
        code, out = self.run_script("import_lesson.py", str(self.lesson), "--part", "zzz")
        self.assertEqual(code, 1)

    def test_todo_on_published_page_is_reported(self):
        (self.site / "a/two.qmd").write_text("# two\n\n<!-- TODO: x -->\n", encoding="utf-8")
        subprocess.run([sys.executable, str(self.site / ".claude/scripts/notation_build.py")], capture_output=True)
        r = subprocess.run([sys.executable, str(self.site / ".claude/scripts/check.py")], capture_output=True, text=True)
        self.assertIn("[todo] a/two.qmd", r.stdout)


if __name__ == "__main__":
    unittest.main()
