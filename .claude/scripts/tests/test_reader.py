"""reader.py（1 文ずつ読む読み手のための道具）のテスト。"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / ".claude" / "scripts"))

import reader  # noqa: E402

PAGE = """---
title: "題"
---

```{python}
x = "セルの中。"
```

一つめの文。二つめの
文が続く。**三つめの文。**

## 見出し {#sec}

- 項目の一。
- 項目の二

$$
a = b
$$ {#eq-x}

| 甲 | 乙 |
|---|---|
| 1 | 2 |

:::: {.claims}
::: {#def-x}
## 名前
畳まれた文。
:::
::::

::: {.check}
問いの文。

::: {.callout-tip collapse="true"}
## 答え
答えの文。
:::
:::

終わりの文。
"""


class Lines(unittest.TestCase):
    def test_one_sentence_per_line(self):
        self.assertEqual(reader.lines(PAGE), [
            "（題）題", "一つめの文。", "二つめの 文が続く。", "**三つめの文。**", "（見出し）見出し", "- 項目の一。", "- 項目の二",
            "（式）a = b", "（表）| 甲 | 乙 |", "（表）| 1 | 2 |", "（畳まれている）定義と証明", "（確かめの問い）", "問いの文。", "（畳まれている）答え", "終わりの文。"])

    def test_short_words_inside_longer_terms(self):
        found = {w: inside for w, _, inside in reader.words(["列を見る。", "この列は、行列の列です。", "行く人がいる。", "行った。"])}
        self.assertEqual(found, {"列": ["行列"]})          # 送り仮名の付く「行く」「行った」は、言葉として数えない

    def test_numbers_shown_before_the_formula_that_gives_them(self):
        found = [(v, i) for v, i, _ in reader.numbers(["確率は $0.4$ とします。", "（式）0.1\\cdot0.4=0.04", "答えは $0.04$ です。", "（表）| F | $0.85$ |", "（式）(0.9,\\ 0.1)A=(0.84,\\ 0.12)", "$0.12$ です。"])]
        self.assertEqual(found, [("0.4", 1), ("0.1", 2), ("0.85", 4), ("0.9", 5)])

    def test_macros_become_letters(self):
        self.assertEqual(reader.expand(r"\at{t+1} \P", {"at": (1, "X_{#1}"), "P": (0, r"\mathbf{P}")}), r"X_{t+1} \mathbf{P}")


class Size(unittest.TestCase):
    def test_counts_only_what_the_reader_sees(self):
        self.assertEqual(reader.size(PAGE), [("（冒頭）", 22, 0), ("見出し", 31, 1)])
        self.assertEqual(reader.size("1. 段。\n\n   $$\n   a=b\n   $$\n\n値は `{python} f(1)` と $x+y$ です。\n\n`{python} g(2)`\n"), [("（冒頭）", 10, 2)])

    def test_sections_side_by_side(self):
        self.assertEqual(reader.grown([("甲", 3, 1), ("乙", 2, 0)], [("甲", 1, 1), ("丙", 4, 2)]),
                         [("甲", 1, 3, 1, 1), ("乙", None, 2, None, 0), ("丙", 4, None, 2, None)])


class Gate(unittest.TestCase):
    """公開済みの文章から変わったページだけを、読ませた記録が無ければ止める。"""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / ".claude" / "scripts").mkdir(parents=True)
        for name in ("reader.py", "pages.py", "terms.py"):
            shutil.copy(REPO / ".claude" / "scripts" / name, self.root / ".claude" / "scripts")
        (self.root / "a.qmd").write_text(PAGE, encoding="utf-8")
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "x")
        self.git("branch", "base")

    def git(self, *a):
        subprocess.run(["git", *a], cwd=self.root, check=True, capture_output=True)

    def run_reader(self, *a):
        return subprocess.run([sys.executable, ".claude/scripts/reader.py", *a], cwd=self.root, capture_output=True, text=True)

    def gate(self):
        return self.run_reader("gate", "--base", "base").returncode

    def test_gate(self):
        page = self.root / "a.qmd"
        self.assertEqual(self.gate(), 0)
        page.write_text(PAGE.replace('x = "セルの中。"', "x = 1"), encoding="utf-8")
        self.assertEqual(self.gate(), 0)                      # 読む人が読む文は変わっていない
        page.write_text(PAGE.replace("終わりの文。", "別の文。"), encoding="utf-8")
        self.assertEqual(self.gate(), 1)
        self.assertEqual(self.run_reader("done", "a.qmd").returncode, 0)
        self.assertEqual(self.gate(), 0)
        page.write_text(PAGE.replace("終わりの文。", "もう一度直した文。"), encoding="utf-8")
        self.assertEqual(self.gate(), 1)                      # 読ませた後に直したら、もう一度読ませる
        page.write_text(PAGE.replace('title: "題"', 'title: "題"\ndraft: true').replace("終わりの文。", "下書きの文。"), encoding="utf-8")
        self.assertEqual(self.gate(), 0)

    def test_unknown_base(self):
        self.assertNotEqual(self.run_reader("gate", "--base", "nowhere").returncode, 0)


if __name__ == "__main__":
    unittest.main()
