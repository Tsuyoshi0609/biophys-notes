"""plans.py と、import_lesson.py --plan のテスト。"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_check import QUARTO, TOML, SCRIPTS, REPO  # noqa: E402
from test_import import CORE  # noqa: E402

PLAN = """# 遷移行列

> 名前: markov-chains
> 状態: 案
> 部: a
> 段: 1
> learn-it: text
> 材料: なし

## 問い

何ステップ先の分布も遷移行列で決まるのはなぜか。

## 立ち位置

サイトの前のページを受ける。ここは渡さない。

## 結論

Chapman–Kolmogorov から決まる。

## 節

### マルコフ性

- 目標: マルコフ性を式で書く。
- 結果: 経路の確率が遷移行列の積になる。
- 主張: 仮定 `markov`「マルコフ性」
- 確かめの問い: 2 ステップの確率は？ → 行列の 2 乗の成分。

## 例

U/B/F で 2 ステップの行列を計算する。

## 関連する話題

- 隠れマルコフ: 一言。

## 言及すべき内容

- 行が今の状態。

## learn-it の形

text

## 確認の記録

利用者の言葉。ここも渡さない。

## learn-it の見直し
"""


class PlansTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(SCRIPTS, self.tmp / ".claude" / "scripts", ignore=shutil.ignore_patterns("tests", "__pycache__"))
        shutil.copytree(REPO / "examples", self.tmp / "examples", ignore=shutil.ignore_patterns("__pycache__"))
        for path, text in {"_quarto.yml": QUARTO, "notation/notation.toml": TOML, "index.qmd": "# top\n",
                           "notation/index.qmd": "# 文字\n", "a/index.qmd": "# a\n",
                           "a/one.qmd": "---\ntitle: one\ndraft: true\n---\n", "a/two.qmd": "---\ntitle: two\ndraft: true\n---\n",
                           "_plans/markov-chains.md": PLAN,
                           "_plans/series.md": "| 2 | `markov-chains` | a | 問い |\n| 3 | `joint-distribution` | a | 問い |\n"}.items():
            p = self.tmp / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_script(self, name: str, *args: str) -> tuple[int, dict]:
        r = subprocess.run([sys.executable, str(self.tmp / ".claude" / "scripts" / name), *args],
                           capture_output=True, text=True, cwd=self.tmp)
        return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])

    def test_brief_needs_approval_and_leaves_out_site_context(self):
        code, out = self.run_script("plans.py", "brief", "markov-chains")
        self.assertEqual(code, 1)
        self.assertIn("承認", out["error"])
        self.assertEqual(self.run_script("plans.py", "set", "markov-chains", "承認")[0], 0)
        code, out = self.run_script("plans.py", "brief", "markov-chains")
        self.assertEqual(code, 0, out)
        text = (self.tmp / out["brief"]).read_text(encoding="utf-8")
        self.assertIn("/learn-it 遷移行列", text)
        self.assertIn("- 目標: マルコフ性を式で書く。", text)
        self.assertIn("(11/12, 1/12, 0)", text)              # U/B/F の値は examples/ubf.py から
        self.assertNotIn("サイト", text)                      # 立ち位置・確認の記録は渡さない
        self.assertNotIn("利用者の言葉", text)
        self.assertNotIn("通しの例", text)                    # 例を共有していることは書き手の都合。learn-it の文に出させない

    def test_status_follows_series(self):
        code, out = self.run_script("plans.py", "status")
        self.assertEqual([r["name"] for r in out["plans"]], ["markov-chains", "joint-distribution"])
        self.assertEqual(out["plans"][1]["state"], "未着手")

    def test_set_records_material(self):
        self.run_script("plans.py", "set", "markov-chains", "材料", "--material", "_lessons/x")
        text = (self.tmp / "_plans/markov-chains.md").read_text(encoding="utf-8")
        self.assertIn("> 状態: 材料", text)
        self.assertIn("> 材料: _lessons/x", text)
        self.assertEqual(self.run_script("plans.py", "set", "markov-chains", "完成")[0], 1)

    def test_import_with_plan_lays_out_sections(self):
        lesson = self.tmp / "_lessons" / "2026-12-18-markov-chains"
        lesson.mkdir(parents=True)
        (lesson / "core.md").write_text(CORE, encoding="utf-8")
        code, out = self.run_script("import_lesson.py", str(lesson), "--part", "a", "--plan", "_plans/markov-chains.md")
        self.assertEqual(code, 0, out)
        page = (self.tmp / "a/markov-chains.qmd").read_text(encoding="utf-8")
        self.assertIn('title: "遷移行列"', page)
        self.assertIn("### マルコフ性\n\n::: {.goal}\nマルコフ性を式で書く。\n:::", page)
        self.assertIn(":::: {.check}\n2 ステップの確率は？", page)
        self.assertIn("行列の 2 乗の成分。", page)
        for h in ("## 導入", "## 関連する話題", "## まとめ", "## 演習", "::: {.used-in}"):
            self.assertIn(h, page)
        self.assertNotIn("通しの例", page)                    # 雛形に書き手の帳簿の節を作らない
        self.assertIn("U/B/F で 2 ステップの行列を計算する。", page)  # 構成案の例はコメントとして残る


if __name__ == "__main__":
    unittest.main()
