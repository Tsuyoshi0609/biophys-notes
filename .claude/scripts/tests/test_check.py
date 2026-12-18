"""check.py と notation_build.py のテスト。

    .venv/bin/python -m unittest discover -s .claude/scripts/tests
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPTS = REPO / ".claude" / "scripts"

QUARTO = """project:
  type: book

book:
  title: "t"
  chapters:
    - index.qmd
    - notation/index.qmd
    - part: a/index.qmd
      chapters:
        - a/one.qmd
        - a/two.qmd
"""

TOML = """[domains]
m = "力学"

[[symbol]]
name = "Ham"
tex = '\\mathcal{H}'
meaning = "ハミルトニアン"
domain = "m"

[[symbol]]
name = "pot"
tex = 'U'
meaning = "ポテンシャル"
domain = "m"
"""

ONE = """---
title: "one"
---

$$
\\Ham = p^2/2 + \\pot(x)
$$ {#eq-h}
"""

TWO_OK = """---
title: "two"
---

[one のページ](one.qmd) の @eq-h を使う。
"""


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(SCRIPTS, self.tmp / ".claude" / "scripts", ignore=shutil.ignore_patterns("tests", "__pycache__"))
        self.write("_quarto.yml", QUARTO)
        self.write("notation/notation.toml", TOML)
        self.write("index.qmd", "# top\n")
        self.write("notation/index.qmd", "# 文字\n")
        self.write("a/index.qmd", "# a\n")
        self.write("a/one.qmd", ONE)
        self.write("a/two.qmd", TWO_OK)
        self.run_script("notation_build.py")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, path: str, text: str) -> None:
        p = self.tmp / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def run_script(self, name: str, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(self.tmp / ".claude" / "scripts" / name), *args],
                              capture_output=True, text=True)

    def check(self) -> tuple[int, str]:
        r = self.run_script("check.py")
        return r.returncode, r.stdout

    def test_clean_tree_passes(self):
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def test_raw_symbol(self):
        self.write("a/two.qmd", TWO_OK + "\n$\\mathcal{H}$ は保存する。\n")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("[raw] a/two.qmd:7", out)

    def test_misspelled_macro(self):
        self.write("a/two.qmd", TWO_OK + "\n$\\ham$ は保存する。\n")
        self.assertIn("[macro]", self.check()[1])

    def test_code_is_not_math(self):
        self.write("a/two.qmd", TWO_OK + "\n`$\\mathcal{H}$` と書かない。\n\n```\n$\\mathcal{H}$\n```\n")
        self.assertEqual(self.check()[0], 0)

    def test_xref_needs_link(self):
        self.write("a/two.qmd", "---\ntitle: two\n---\n\n@eq-h を使う。\n")
        self.assertIn("[xref] a/two.qmd:5", self.check()[1])

    def test_undefined_and_duplicate_label(self):
        self.write("a/two.qmd", TWO_OK + "\n@eq-none\n\n$$x$$ {#eq-h}\n")
        out = self.check()[1]
        self.assertIn("@eq-none の指す先が無い", out)
        self.assertIn("eq-h は", out)

    def test_toc(self):
        self.write("a/three.qmd", "# three\n")
        self.assertIn("[toc] a/three.qmd", self.check()[1])

    def test_underscore_files_are_skipped(self):
        self.write("_lessons/x/page.qmd", "$\\mathcal{H}$\n")
        self.assertEqual(self.check()[0], 0)

    def test_stale_notation(self):
        self.write("notation/notation.toml", TOML.replace("\\mathcal{H}", "H"))
        out = self.check()[1]
        self.assertIn("[notation] _macros.html", out)
        self.assertEqual(self.run_script("notation_build.py").returncode, 0)
        self.assertEqual(self.check()[0], 0)

    def test_bad_notation(self):
        self.write("notation/notation.toml", TOML + '\n[[symbol]]\nname = "mu"\ntex = \'U\'\nmeaning = "x"\ndomain = "m"\n')
        out = self.check()[1]
        self.assertIn("既にある命令", out)
        self.assertIn("同じ書き方", out)

    def test_freeze(self):
        self.write("a/two.qmd", TWO_OK + "\n```{python}\n1 + 1\n```\n")
        self.assertIn("[freeze] a/two.qmd", self.check()[1])

    def test_private_words(self):
        self.write(".claude/private-words.txt", "# 公開しない語\n秘密の手法\n")
        self.write("a/two.qmd", TWO_OK + "\n秘密の手法 を使う。\n")
        self.assertIn("[private]", self.check()[1])


if __name__ == "__main__":
    unittest.main()
