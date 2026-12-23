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
> 前提: なし
> 材料: なし

## 目的

行列の積を知っている学部生が、何ステップ先の分布も遷移行列で決まる理由を言えるようになる。

## 芯

1 ステップ先の分布は、今の分布に遷移行列を右から掛けたものになる。

## 完成像

読んだ人が、2 ステップ先の確率を手で計算できる。

## 芯から導けること

- k ステップ先の分布は、遷移行列の k 乗を掛けたものになる。

## 約束

- 遷移行列の各行の和は 1 である。

## 条件

- 行が今の状態。
- 例は U/B/F の 3 状態の連鎖を使う。

## 述べるなら誤ってはいけないこと

- 和が 1 でない行は、確率を表さない。

## 立ち位置

サイトの前のページを受ける。ここは渡さない。

## 見直し

図が無く、流れがつかめない。
"""


class PlansTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(SCRIPTS, self.tmp / ".claude" / "scripts", ignore=shutil.ignore_patterns("tests", "__pycache__"))
        shutil.copytree(REPO / "examples", self.tmp / "examples", ignore=shutil.ignore_patterns("__pycache__"))
        for path, text in {"_quarto.yml": QUARTO, "notation/notation.toml": TOML, "index.qmd": "# top\n",
                           "notation/index.qmd": "# 文字\n", "a/index.qmd": "# a\n",
                           "a/one.qmd": "---\ntitle: one\ndraft: true\n---\n", "a/two.qmd": "---\ntitle: two\ndraft: true\n---\n",
                           "docs/plans/markov-chains.md": PLAN,
                           "progress/plans/series.md": "| 2 | `markov-chains` | a | 問い |\n| 3 | `joint-distribution` | a | 問い |\n"}.items():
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
        self.assertTrue(out["brief"].startswith("docs/lessons/"), out)   # 依頼文は経過ファイルの置き場所に
        text = (self.tmp / out["brief"]).read_text(encoding="utf-8")
        self.assertIn("/learn-it 遷移行列", text)
        self.assertIn("2 ステップ先の確率を手で計算できる。", text)     # 目的・完成像・条件・見直しを渡す
        self.assertIn("図が無く、流れがつかめない。", text)
        self.assertIn("右から掛けたもの", text)                # 芯を渡す
        promise = text.split("## 約束")[1].split("\n## ")[0]
        self.assertIn("本文で説明するのは、芯へ向かうのに要る分だけ", promise)   # 約束は主張として置けばよい
        self.assertIn("各行の和は 1", promise)
        for kept in ("述べるなら誤ってはいけないこと", "和が 1 でない行", "芯から導けること", "k 乗"):
            self.assertNotIn(kept, text)                      # 渡した行は説明することになる。読み手にだけ渡す（.claude/guides/page-format.md）
        self.assertIn("(0.9, 0.1, 0)", text)                 # U/B/F の値は examples/ubf.py から、小数で
        self.assertNotIn("分数のまま", text)                  # 読む人に見せる数は小数（.claude/guides/page-format.md）
        self.assertIn("✓", text)                              # 触れる部品の判断基準を渡す（.claude/guides/page-figures.md）
        self.assertIn("です・ます", text)                      # 固定する線
        self.assertNotIn("サイト", text)                      # 立ち位置は渡さない
        for word in ("1 節 1 項目", "core.md", "目標:", "確かめの問いを使い"):
            self.assertNotIn(word, text)                      # 作り方・構成を指定しない（.claude/guides/rules.md）

    def test_brief_allows_a_plan_without_the_optional_field(self):
        self.run_script("plans.py", "set", "markov-chains", "承認")
        p = self.tmp / "docs/plans/markov-chains.md"
        t = p.read_text(encoding="utf-8")
        i, j = t.index("## 述べるなら誤ってはいけないこと"), t.index("## 立ち位置")
        p.write_text(t[:i] + t[j:], encoding="utf-8")
        code, out = self.run_script("plans.py", "brief", "markov-chains")
        self.assertEqual(code, 0, out)
        self.assertNotIn("述べるなら誤ってはいけないこと", (self.tmp / out["brief"]).read_text(encoding="utf-8"))

    def test_facts_hand_the_checker_promises_conditions_and_guards(self):
        r = subprocess.run([sys.executable, str(self.tmp / ".claude" / "scripts" / "plans.py"), "facts", "markov-chains"],
                           capture_output=True, text=True, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        for kept in ("各行の和は 1", "行が今の状態", "和が 1 でない行は、確率を表さない。"):
            self.assertIn(kept, r.stdout)
        for left in ("2 ステップ先", "k 乗", "前のページを受ける"):
            self.assertNotIn(left, r.stdout)

    def test_brief_refuses_a_plan_without_the_required_fields(self):
        self.run_script("plans.py", "set", "markov-chains", "承認")
        p = self.tmp / "docs/plans/markov-chains.md"
        p.write_text(p.read_text(encoding="utf-8").replace("## 完成像", "## 結論"), encoding="utf-8")
        code, out = self.run_script("plans.py", "brief", "markov-chains")
        self.assertEqual(code, 1)
        self.assertIn("完成像", out["error"])

    def test_brief_refuses_a_plan_with_template_questions_left(self):
        self.run_script("plans.py", "set", "markov-chains", "承認")
        p = self.tmp / "docs/plans/markov-chains.md"
        p.write_text(p.read_text(encoding="utf-8").replace("## 完成像\n", "## 完成像\n\n〔読み終えた人に何を頼むとできるか〕\n"),
                     encoding="utf-8")
        code, out = self.run_script("plans.py", "brief", "markov-chains")
        self.assertEqual(code, 1)
        self.assertIn("完成像", out["error"])

    def test_status_follows_series(self):
        code, out = self.run_script("plans.py", "status")
        self.assertEqual([r["name"] for r in out["plans"]], ["markov-chains", "joint-distribution"])
        self.assertEqual(out["plans"][1]["state"], "未着手")

    def test_set_records_material(self):
        self.run_script("plans.py", "set", "markov-chains", "材料", "--material", "docs/lessons/x")
        text = (self.tmp / "docs/plans/markov-chains.md").read_text(encoding="utf-8")
        self.assertIn("> 状態: 材料", text)
        self.assertIn("> 材料: docs/lessons/x", text)
        self.assertEqual(self.run_script("plans.py", "set", "markov-chains", "完成")[0], 1)

    def test_import_with_plan_keeps_the_brief_as_comments(self):
        lesson = self.tmp / "_lessons" / "2026-12-18-markov-chains"
        lesson.mkdir(parents=True)
        (lesson / "core.md").write_text(CORE, encoding="utf-8")
        code, out = self.run_script("import_lesson.py", str(lesson), "--part", "a", "--plan", "docs/plans/markov-chains.md")
        self.assertEqual(code, 0, out)
        page = (self.tmp / "a/markov-chains.qmd").read_text(encoding="utf-8")
        self.assertIn('title: "遷移行列"', page)
        self.assertIn("構成案の完成像: 読んだ人が、2 ステップ先の確率を手で計算できる。", page)   # コメントとして残る
        self.assertNotIn("{.goal}", page)                    # 本文の節を先に決めない
        for h in ("## 導入", "## 関連する話題", "## 演習", "::: {.used-in}"):
            self.assertNotIn(h, page)                        # 雛形の節に振り分けない（材料の筋のまま）

if __name__ == "__main__":
    unittest.main()
