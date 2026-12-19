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

# learn-it の触れるページ（題・問いから始まる筋・式・スクリプトが入れる数・図・操作の部品）
PAGE = """<!doctype html><html><head><title>t</title><style>p{}</style><script src="https://x/y.js"></script></head>
<body><main>
<h1>詳細つり合い</h1>
<p>平衡では、行きと帰りの流れが等しくなります。なぜでしょう。</p>
<figure id="fig-core"><svg viewBox="0 0 10 10"><rect/></svg><figcaption>流れの絵</figcaption></figure>
<h2 id="flow">流れは $\\Ham$ で決まります</h2>
<p>2 つの状態の間の流れを $$p_A k_{AB} = p_B k_{BA} \\tag{1}$$ と書きます。流れは <span class="tx" data-tex="[[jAB]]"></span> です。</p>
<img src="parts/a.png" alt="a">
<table id="rates"><thead><tr><th>から</th><th>へ</th></tr></thead><tbody></tbody></table>
<div class="widget" id="tester"><h3>試す</h3><input type="range"><button>実行</button></div>
<h2 id="next">定常との違い</h2>
<p>定常は、流れの和が 0 になることです。</p>
<script>document.querySelectorAll('.tx')</script>
</main></body></html>"""


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.site = self.tmp / "site"
        shutil.copytree(SCRIPTS, self.site / ".claude" / "scripts", ignore=shutil.ignore_patterns("tests", "__pycache__"))
        for path, text in {"_quarto.yml": QUARTO + "    - b/index.qmd\n", "notation/notation.toml": TOML,
                           "index.qmd": "# top\n", "notation/index.qmd": "# 文字\n",
                           "a/index.qmd": "# a\n\n- [one](one.qmd)\n", "a/one.qmd": "---\ntitle: one\ndraft: true\n---\n\n$\\Ham = \\pot$\n", "a/two.qmd": "---\ntitle: two\ndraft: true\n---\n",
                           "b/index.qmd": "# b\n"}.items():
            p = self.site / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        self.lesson = self.tmp / "2026-12-18-detailed-balance"
        self.lesson.mkdir()
        (self.lesson / "core.md").write_text(CORE, encoding="utf-8")
        (self.lesson / "index.html").write_text(PAGE, encoding="utf-8")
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

    def check(self) -> subprocess.CompletedProcess:
        subprocess.run([sys.executable, str(self.site / ".claude/scripts/notation_build.py")], capture_output=True)
        return subprocess.run([sys.executable, str(self.site / ".claude/scripts/check.py")], capture_output=True, text=True)

    def test_import_keeps_the_lesson_order_then_publish(self):
        code, out = self.run_script("import_lesson.py", str(self.lesson), "--part", "a", "--after", "one")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["page"], "a/detailed-balance.qmd")
        self.assertEqual((out["figures"], out["widgets"], out["numbers"]), (1, ["tester"], 1))
        page = (self.site / "a/detailed-balance.qmd").read_text(encoding="utf-8")
        self.assertIn("draft: true", page)
        self.assertIn('title: "詳細つり合い"', page)
        # learn-it の筋がそのままの順で入る。雛形の節に振り分けない
        order = [page.index(x) for x in ("なぜでしょう", "流れの絵", "## 流れは $\\Ham$ で決まります", "\\tag{1}", "jAB",
                                          "media/detailed-balance/parts/a.png", 'data-anchor="tester"', "## 定常との違い")]
        self.assertEqual(order, sorted(order))
        for h in ("## 導入", "## 前提", "## 演習", "## まとめ", "{.prereq}", "{.used-in}", "材料:"):
            self.assertNotIn(h, page)
        self.assertNotIn("querySelectorAll", page)              # スクリプトは写さない
        self.assertIsNone(re.search(r'<iframe src="[^"]*#', page))  # src に # を付けると、読む人のページごと部品の位置へ飛ぶ
        self.assertIn("<!-- TODO: 数 jAB", page)                # スクリプトが入れる数は、セルで計算する所として残る
        self.assertIn("<!-- TODO: 表 #rates の行は", page)          # スクリプトが行を入れる表も
        self.assertIn('src="media/detailed-balance.vtt"', page)
        self.assertTrue((self.site / "a/media/detailed-balance/parts/a.png").is_file())
        vtt = (self.site / "a/media/detailed-balance.vtt").read_text(encoding="utf-8")
        self.assertTrue(vtt.startswith("WEBVTT") and "00:00:02.500" in vtt)
        yml = (self.site / "_quarto.yml").read_text(encoding="utf-8").splitlines()
        i = yml.index("        - a/one.qmd")
        self.assertEqual(yml[i + 1], "        - a/detailed-balance.qmd")

        r = self.check()                                        # 材料の見出しは文の形のまま写るので、check が見出しだけを拾う
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual([l.split("]")[0] for l in r.stdout.splitlines() if l.startswith("[")], ["[heading"], r.stdout)
        page = page.replace("## 流れは $\\Ham$ で決まります", "## 流れと $\\Ham$")   # 見出しを索引のラベルに直す
        (self.site / "a/detailed-balance.qmd").write_text(page, encoding="utf-8")
        r = self.check()                                        # 下書きのままなら check は通る（TODO は下書きでは問題にしない）
        self.assertEqual(r.returncode, 0, r.stdout)

        code, out = self.run_script("publish_page.py", "a/detailed-balance.qmd")   # TODO が残っていれば公開しない
        self.assertEqual(code, 1)
        self.assertIn("TODO", out["error"])
        cleaned = re.sub(r"<!-- TODO.*?-->", "", page, flags=re.S)
        (self.site / "a/detailed-balance.qmd").write_text(cleaned, encoding="utf-8")
        code, out = self.run_script("publish_page.py", "a/detailed-balance.qmd")
        self.assertEqual(code, 0, out)
        self.assertNotIn("draft: true", (self.site / "a/detailed-balance.qmd").read_text(encoding="utf-8"))
        self.assertEqual((self.site / "a/index.qmd").read_text(encoding="utf-8"), "# a\n\n- [one](one.qmd)\n")  # 入口は触らない

    def test_core_only_lesson_keeps_its_sections(self):
        (self.lesson / "index.html").unlink()
        code, out = self.run_script("import_lesson.py", str(self.lesson), "--part", "a")
        self.assertEqual(code, 0, out)
        page = (self.site / "a/detailed-balance.qmd").read_text(encoding="utf-8")
        self.assertIn('title: "詳細つり合い"', page)
        order = [page.index(x) for x in ("## 1 文の答え", "## 要点", "## 誤解", "## 確かめの問い")]
        self.assertEqual(order, sorted(order))
        self.assertNotIn("## 演習", page)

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
        self.assertIn("[todo] a/two.qmd", self.check().stdout)


if __name__ == "__main__":
    unittest.main()
