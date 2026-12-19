"""check.py と notation_build.py のテスト。

    .venv/bin/python -m unittest discover -s .claude/scripts/tests
"""
from __future__ import annotations

import json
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
draft: true
---

:::: {.claims}
::: {#def-h}
## ハミルトニアン

$$
\\Ham = p^2/2 + \\pot(x)
$$ {#eq-h}
:::
::::
"""

TWO_OK = """---
title: "two"
draft: true
---

@def-h を使う。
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

    def test_law_and_examples(self):
        self.write("a/two.qmd", TWO_OK + """
:::: {.claims}
::: {#law-newton}
力は運動量の時間微分に等しい。

ニュートンの運動方程式
:::
::::

::: {#exm-ball}
## 落ちる球
@law-newton を使う。
:::

:::: {.claims}
::: {#thm-ok}
## 法則から
主張。
:::

::: {.proof}
@law-newton と @def-h から。
:::
::::
""")
        code, out = self.check()
        self.assertEqual(code, 0, out)
        r = self.run_script("logic_build.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        g = json.loads((self.tmp / "_logic" / "graph.json").read_text(encoding="utf-8"))
        ids = {n["id"] for n in g["nodes"]}
        self.assertNotIn("exm-ball", ids)
        self.assertEqual({n["id"]: n["assumptions"] for n in g["nodes"]}["thm-ok"], ["law-newton"])
        self.assertEqual(g["fields"], [{"id": "a", "name": "a"}])
        # 畳みの題は、その囲みに入っている主張の種類から付く（定義しか無い囲みを「定義と定理」と呼ばない）
        self.assertEqual(g["pages"]["a/one.qmd"]["claims"], ["この節の定義"])
        self.assertEqual(g["pages"]["a/two.qmd"]["claims"], ["この節の法則", "この節の定理"])
        again = self.run_script("logic_build.py")
        g2 = json.loads((self.tmp / "_logic" / "graph.json").read_text(encoding="utf-8"))
        self.assertEqual([n["pca"] for n in g["nodes"]], [n["pca"] for n in g2["nodes"]])

    def test_contents_hold_every_page_under_its_nearest_part(self):
        # トップの目次は、部の入口（.part-pages）ごとに全ページを並べる。入れ子のフォルダのページも、ページの無い部も落とさない
        entry = "---\ntitle: \"{}\"\n---\n\n::: {{.part-pages}}\n:::\n"
        self.write("_quarto.yml", QUARTO + "        - a/deep/three.qmd\n    - b/index.qmd\n")
        self.write("a/index.qmd", entry.format("部 a"))
        self.write("b/index.qmd", entry.format("部 b"))
        self.write("a/deep/three.qmd", "---\ntitle: \"three\"\n---\n")
        r = self.run_script("logic_build.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        g = json.loads((self.tmp / "_logic" / "graph.json").read_text(encoding="utf-8"))
        self.assertEqual(g["parts"], [{"index": "a/index.qmd", "pages": ["a/one.qmd", "a/two.qmd", "a/deep/three.qmd"]},
                                      {"index": "b/index.qmd", "pages": []}])

    def test_statement_must_not_rest_on_example(self):
        self.write("a/two.qmd", TWO_OK + """
::: {#exm-ball}
## 落ちる球
:::

:::: {.claims}
::: {#thm-bad}
## 例に依る
:::

::: {.proof}
@exm-ball から。
:::
::::
""")
        self.assertIn("thm-bad が具体例 @exm-ball に依っている", self.check()[1])

    def test_concrete_system_must_be_an_example(self):
        self.write("a/two.qmd", TWO_OK + """
:::: {.claims}
::: {#def-well}
## 二重井戸ポテンシャル

二重井戸ポテンシャルと呼ぶ。
:::
::::

::: {#exm-well-ok}
## 二重井戸ポテンシャル

二重井戸ポテンシャルと呼ぶ。
:::
""")
        out = self.check()[1]
        self.assertIn("def-well の文が特定の系（二重井戸）を指している", out)
        self.assertNotIn("exm-well-ok の文", out)

    def test_colors_written_in_pages(self):
        self.write("a/two.qmd", TWO_OK + """
```{python}
ax.plot(x, y, color="tab:red")
ax.imshow(z, cmap="viridis")
```

```{mermaid}
flowchart LR
  A --> B
  style A fill:#aa3300
```

<span style="background: rgb(10, 20, 30)">字</span>

強調は $\\textcolor{red}{x}$ で。
""")
        out = self.check()[1]
        lines = [l for l in out.splitlines() if l.startswith("[color]")]
        self.assertEqual(len(lines), 5, out)
        # 1 行に 1 件。ラベル（{#def-h}）・見出し・式の番号は色ではない
        self.assertNotIn("one.qmd", "\n".join(lines))

    def test_colors_named_by_role_pass(self):
        # 色を役の名前（_theme/roles.py の R）で引くのは、値を書いたことにならない
        self.write("a/two.qmd", TWO_OK + """
```{python}
ax.plot(x, y, color=R.main)
ax.imshow(z, cmap=R.cmap)
ax.bar(x, h, color=R.sub, edgecolor="black")
```
""")
        out = self.check()[1]
        lines = [l for l in out.splitlines() if l.startswith("[color]")]
        self.assertEqual(len(lines), 1, out)
        self.assertIn("edgecolor", lines[0])

    def test_headings_are_short_noun_phrases(self):
        self.write("a/two.qmd", """---
title: "理想気体の状態方程式を、分子の運動から導く道筋と、その前提"
draft: true
---

@def-h を使う。

## 理想気体の状態方程式

## 圧力を分子の衝突から求めると、温度が出ます

## 内部エネルギーの 2 通りの計算

## 温度とは何か？

::: {.fold title="長い題の畳みは、目次に出ないので拾わない"}
## 囲みの中の見出しは、目次に出ないので拾いません
:::
""")
        out = self.check()[1]
        lines = [l for l in out.splitlines() if l.startswith("[heading]")]
        self.assertEqual(len(lines), 3, out)
        self.assertTrue(any("two.qmd:1:" in l for l in lines), out)       # 題が長い
        self.assertTrue(any("分子の衝突から" in l for l in lines), out)   # 文の形
        self.assertTrue(any("何か？" in l for l in lines), out)           # 疑問文

    def test_claims_stay_out_of_the_reading_flow(self):
        # 主張は節の終わりの .claims にまとめる。読む流れの中に置いたら拾う。本文の節の切り方・節の名前は確かめない
        inside = """---
title: "two"
---

### 好きな節

本文で説明する。

:::: {.claims}
::: {#def-a}
## A

本文。
:::
::::
"""
        self.write("a/two.qmd", inside)
        out = self.check()[1]
        self.assertNotIn("def-a", out)
        self.assertNotIn("[structure]", out)
        self.write("a/two.qmd", inside.replace(":::: {.claims}\n", "").replace(":::\n::::\n", ":::\n"))
        self.assertIn("def-a が読む流れの中にある", self.check()[1])

    def test_look_settings_belong_to_the_theme(self):
        # 図の字体・rc をページで決めると、機械ごとに違う警告がページに出る。見た目はテーマ（theme_build.py）だけで決める
        self.write("a/two.qmd", TWO_OK + """
```{python}
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = ["X"]
ax.set_title("t", fontname="X")
```
""")
        lines = [l for l in self.check()[1].splitlines() if l.startswith("[look]")]
        self.assertEqual(len(lines), 2, lines)

    def test_cell_stderr_is_reported(self):
        # セルの警告は、そのままページに出る。_freeze/ の出力に stderr があれば拾う
        page = TWO_OK + "\n```{python}\nprint(1)\n```\n"
        self.write("a/two.qmd", page)
        import hashlib
        md = "::: {.cell-output .cell-output-stderr}\n```\nfindfont: Font family 'Z' not found.\nsecond\n```\n:::\n"
        self.write("_freeze/a/two/execute-results/html.json",
                   json.dumps({"hash": hashlib.md5(page.encode("utf-8")).hexdigest(), "result": {"markdown": md}}))
        out = self.check()[1]
        self.assertIn("[output] a/two.qmd: セルが stderr を出し", out)
        self.assertIn("findfont: Font family 'Z' not found. ほか 1 行", out)
        self.write("_freeze/a/two/execute-results/html.json",
                   json.dumps({"hash": hashlib.md5(page.encode("utf-8")).hexdigest(), "result": {"markdown": "1\n"}}))
        self.assertNotIn("[output]", self.check()[1])

    def test_clean_tree_passes(self):
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def test_raw_symbol(self):
        self.write("a/two.qmd", TWO_OK + "\n$\\mathcal{H}$ は保存する。\n")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("[raw] a/two.qmd:8", out)

    def test_misspelled_macro(self):
        self.write("a/two.qmd", TWO_OK + "\n$\\ham$ は保存する。\n")
        self.assertIn("[macro]", self.check()[1])

    def test_code_is_not_math(self):
        self.write("a/two.qmd", TWO_OK + "\n`$\\mathcal{H}$` と書かない。\n\n```\n$\\mathcal{H}$\n```\n")
        self.assertEqual(self.check()[0], 0)

    def test_cross_page_equation_is_refused(self):
        self.write("a/two.qmd", "---\ntitle: two\n---\n\n@eq-h を使う。\n")
        self.assertIn("[xref] a/two.qmd:5", self.check()[1])

    def test_logic_rules(self):
        self.write("a/two.qmd", TWO_OK + """
:::: {.claims}
::: {#thm-a}
## 根拠なし
主張。
:::
::::

:::: {.claims}
::: {#thm-b}
## 証明なし
@def-h による。
:::
::::

:::: {.claims}
::: {#lem-c .cited}
## 出典なし
:::
::::

:::: {.claims}
::: {#def-d}
## 定理に依る定義
@thm-e を使う。
:::
::::

:::: {.claims}
::: {#thm-e}
## 輪 1
:::

::: {.proof}
@thm-f から。
:::
::::

:::: {.claims}
::: {#thm-f}
## 輪 2
:::

::: {.proof}
@thm-e から。
:::
::::
""")
        out = self.check()[1]
        self.assertIn("thm-b に証明", out)
        self.assertIn("lem-c は .cited なのに source", out)
        self.assertIn("def-d（定義）が定理などに依っている", out)
        self.assertIn("依存の輪", out)
        self.assertIn("thm-a に証明", out)

    def test_logic_ok(self):
        self.write("a/two.qmd", TWO_OK + """
:::: {.claims}
::: {#asm-m}
次の状態は今の状態だけで決まる。

マルコフ性
:::
::::

:::: {.claims}
::: {#thm-g}
## 良い定理
主張。
:::

::: {.proof}
@def-h と @asm-m から。
:::
::::

:::: {.claims}
::: {#thm-p .cited source="Seneta 2006, Thm 1.1"}
## 引用
:::
::::
""")
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def test_private_pages(self):
        self.write("_quarto-private.yml", "book:\n  chapters:\n    - part: p/index.qmd\n      chapters:\n        - p/s.qmd\n")
        self.write("p/index.qmd", "# p\n")
        self.write("p/s.qmd", "---\ntitle: s\ndraft: true\n---\n\n:::: {.claims}\n::: {#thm-s}\n## 秘密\n:::\n\n::: {.proof}\n@def-h から。\n:::\n::::\n")
        self.write(".claude/private-words.txt", "秘密\n")
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.write("a/two.qmd", TWO_OK + "\n@thm-s を使う。\n")
        out = self.check()[1]
        self.assertIn("公開のページから非公開のページ", out)

    def test_wording(self):
        words = {"format": "", "terms": [{"ja": "遷移行列", "en": "transition matrix", "description": "",
                                           "avoid": {"ja": ["推移行列"], "en": []}}]}
        self.write("progress/WORDING.json", json.dumps(words, ensure_ascii=False))
        self.write("a/two.qmd", TWO_OK + "\n遷移行列（推移行列とも呼びます）を使う。\n")
        self.assertEqual(self.check()[0], 0)                      # 別名の紹介は拾わない
        self.write("a/two.qmd", TWO_OK + "\n推移行列を使う。\n")
        self.write("docs/plans/x.md", "# x\n\n推移行列の話。\n")
        out = self.check()[1]
        self.assertIn("[wording] a/two.qmd:", out)
        self.assertIn("[wording] docs/plans/x.md:3", out)

    def test_wording_except_and_later(self):
        term = {"ja": "分子", "en": "molecule", "description": "", "avoid": {"ja": ["鎖"], "en": []}, "except": ["連鎖"], "later": ["a/one.qmd"]}
        self.write("progress/WORDING.json", json.dumps({"format": "", "terms": [term]}, ensure_ascii=False))
        self.write("a/one.qmd", ONE + "\n鎖を見る。\n")          # まだ直していないページ
        self.write("a/two.qmd", TWO_OK + "\n連鎖を見る。\n")      # 別の用語
        self.assertEqual(self.check()[0], 0)
        self.write("a/two.qmd", TWO_OK + "\n連鎖の鎖を見る。\n")
        self.write("a/media/two/widgets.js", "// 部品\nconst label = '鎖の数';\n")
        out = self.check()[1]
        self.assertIn("[wording] a/two.qmd:", out)
        self.assertIn("[wording] a/media/two/widgets.js:2", out)
        self.assertNotIn("[wording] a/one.qmd", out)

    def test_undefined_and_duplicate_label(self):
        self.write("a/two.qmd", TWO_OK + "\n@eq-none\n\n$$x$$ {#eq-h}\n")
        out = self.check()[1]
        self.assertIn("@eq-none の指す先が無い", out)
        self.assertIn("eq-h は", out)

    def test_toc(self):
        self.write("a/three.qmd", "# three\n")
        self.assertIn("[toc] a/three.qmd", self.check()[1])

    def test_material_and_underscore_dirs_are_skipped(self):
        self.write("docs/lessons/x/page.qmd", "$\\mathcal{H}$\n")
        self.write("_work/x/page.qmd", "$\\mathcal{H}$\n")
        self.write("progress/plans/x.qmd", "$\\mathcal{H}$\n")
        self.assertEqual(self.check()[0], 0)

    def test_stale_notation(self):
        self.write("notation/notation.toml", TOML.replace("\\mathcal{H}", "H"))
        out = self.check()[1]
        self.assertIn("[notation] _macros.html", out)
        self.assertEqual(self.run_script("notation_build.py").returncode, 0)
        self.assertEqual(self.check()[0], 0)

    def test_notation_grows_with_pages(self):
        self.assertIn("[one](../a/one.qmd)", (self.tmp / "notation/_table.md").read_text(encoding="utf-8"))  # 初めて使うページ
        self.write("notation/notation.toml", TOML + '\n[[symbol]]\nname = "temp"\ntex = \'T\'\nmeaning = "温度"\ndomain = "m"\n')
        self.run_script("notation_build.py")
        out = self.check()[1]
        self.assertIn("\\temp（温度）はどのページも使っていない", out)
        self.write("a/two.qmd", TWO_OK + "\n$\\temp$ を使う。\n")
        self.assertIn("[notation] notation/_table.md", self.check()[1])     # 初めて使うページが変わった
        self.run_script("notation_build.py")
        self.assertEqual(self.check()[0], 0)
        self.assertIn("[two](../a/two.qmd)", (self.tmp / "notation/_table.md").read_text(encoding="utf-8"))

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
