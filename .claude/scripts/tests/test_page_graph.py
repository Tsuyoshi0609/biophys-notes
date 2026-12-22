"""page_graph.py（ページどうしの依存）と、それを使う check.py・plans.py のテスト。"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_check import CheckTest as Base  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import reader  # noqa: E402

RULE = "# 依存\n\n## 判断基準\n\n依存とは、済んだこととして受け取るもの。\n\n### 細目\n\n問う。\n\n## 記録\n\nここは渡さない。\n"
SCOPE = "# 範囲\n\n## 前提として置くこと\n\n- **行列の積を知っている。**\n- 〔未決〕\n\n## 扱わないこと\n\n- 別の話。\n"
SERIES = "| # | 名前 | 部 | 問い |\n|---|---|---|---|\n| 1 | `one` | a | 一の問い |\n| 2 | `two` | a | 二の問い |\n| 3 | `three` | a | 三の問い |\n| 4 | `four` | a | 四の問い |\n"
QUARTO = "project:\n  type: book\n\nbook:\n  title: \"t\"\n  chapters:\n    - index.qmd\n    - notation/index.qmd\n    - part: a/index.qmd\n      chapters:\n        - a/one.qmd\n        - a/two.qmd\n        - a/three.qmd\n"


def page(title: str, body: str, draft: bool = False) -> str:
    return f"---\ntitle: \"{title}\"\n" + ("draft: true\n" if draft else "") + f"---\n\n{body}\n"


def need(name: str, to: str, quote: str) -> str:
    return f'[[{name}.needs]]\npage = "{to}"\nwhat = "規則"\nquote = "{quote}"\nwhy = "問いが崩れる"\n\n'


def plan(name: str, before: str) -> str:
    return f"# {name}\n\n> 名前: {name}\n> 状態: 案\n> 部: a\n> 段: 1\n{before}> 材料: なし\n\n## 目的\n\n狙い。\n"


class PageGraphTest(Base):
    """one ← two ← three の順に依存する 3 ページ。"""

    def setUp(self):
        super().setUp()
        self.write("_quarto.yml", QUARTO)
        self.write("a/one.qmd", page("one", "$\\Ham = \\pot$ を決めます。"))
        self.write("a/two.qmd", page("two", "[規則](one.qmd#x)を使います。"))
        self.write("a/three.qmd", page("three", "**規則**を、[前のページ](../a/two.qmd)から受け取ります。"))
        self.write(".claude/guides/page-deps.md", RULE)
        self.write("progress/policy/scope.md", SCOPE)
        self.write("progress/plans/series.md", SERIES)
        self.record(need("two", "one", "規則を使います。") + need("three", "two", "規則を、前のページから受け取ります。"))
        self.run_script("notation_build.py")

    def record(self, needs: str) -> None:
        self.write("progress/plans/page-graph.toml", "[one]\n\n[two]\n\n[three]\n\n" + needs)

    def graph(self, *args: str) -> tuple[int, str]:
        r = self.run_script("page_graph.py", *args)
        return r.returncode, r.stdout + r.stderr

    def test_one_way_passes(self):
        code, out = self.check()
        self.assertEqual(code, 0, out)
        code, out = self.graph("show")
        self.assertEqual(code, 0, out)
        self.assertIn("two\n  → one: 規則", out)

    def test_loop_over_three_pages_stops_only_published_pages(self):
        self.write("a/one.qmd", page("one", "$\\Ham = \\pot$ は[三](three.qmd)から。"))
        self.record(need("two", "one", "規則を使います。") + need("three", "two", "規則を、前のページから受け取ります。") + need("one", "three", "は三から。"))
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("依存の輪", out)
        code, out = self.graph("loops")
        self.assertEqual(code, 1)
        for word in ("文: は三から。", "理由: 問いが崩れる", "輪 1 個"):
            self.assertIn(word, out)
        self.write("a/three.qmd", page("three", "**規則**を、[前のページ](../a/two.qmd)から受け取ります。", draft=True))
        code, out = self.check()
        self.assertEqual(code, 0, out)                        # 下書きが入る輪は知らせるだけ
        self.assertIn("（お知らせ）[graph]", out)

    def test_published_page_needs_a_judgement(self):
        self.write("progress/plans/page-graph.toml", "[one]\n\n[three]\n\n" + need("three", "two", "規則を、前のページから受け取ります。"))
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("a/two.qmd: 依存を判定した記録が無い", out)

    def test_old_quote_and_lost_link(self):
        self.write("a/two.qmd", page("two", "規則を書き換えました。"))
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("two の根拠の文が、今のページに無い", out)
        self.assertIn("one に依存しているのに、本文にリンクが無い", out)

    def test_quote_may_use_the_shown_symbols(self):
        self.write("a/two.qmd", page("two", "[規則](one.qmd#x)で $\\Ham$ を使います。"))
        for quote in ("規則で $\\\\Ham$ を使います。", "規則で $\\\\mathcal{H}$ を使います。"):
            self.record(need("two", "one", quote) + need("three", "two", "規則を、前のページから受け取ります。"))
            code, out = self.check()
            self.assertEqual(code, 0, out)

    def test_page_that_does_not_exist_yet(self):
        self.record(need("two", "four", "規則を使います。") + need("three", "two", "規則を、前のページから受け取ります。"))
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("two が依存する four は、まだ無いページである", out)

    def test_broken_record_is_told(self):
        self.write("progress/plans/page-graph.toml", '[one]\n[[one.needs]]\npage = "two"\n')
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("what・quote・why が無い", out)

    def test_pack_hides_the_answer_and_carries_the_criterion(self):
        self.write("docs/plans/four.md", plan("four", "> 前提: three\n"))
        self.write("a/two.qmd", page("two", "[規則](one.qmd#x)を使います。\n\n<div class=\"widget\" id=\"w\"></div>\n\n```{=html}\n<b>印</b>\n```"))
        code, out = self.graph("pack", "two", str(self.tmp / "out"))
        self.assertEqual(code, 0, out)
        text = {n: (self.tmp / "out" / n).read_text(encoding="utf-8") for n in ("page.md", "site.md", "brief.md")}
        self.assertIn("規則を使います。", text["page.md"])
        self.assertNotIn("one.qmd", text["page.md"])           # リンクは答えを教える
        self.assertEqual(text["page.md"].count("この写しでは省いた"), 1)
        self.assertNotIn("<b>", text["page.md"])
        self.assertIn("問う。", text["brief.md"])
        self.assertIn("行列の積を知っている。", text["brief.md"])
        for word in ("ここは渡さない", "未決", "別の話"):
            self.assertNotIn(word, text["brief.md"])
        self.assertIn("- three → two", text["site.md"])
        self.assertIn("- four → three", text["site.md"])        # まだ判定していないページは、構成案の前提
        self.assertNotIn("- two → one", text["site.md"])        # 読むページの前の判定は見せない
        self.assertIn("- four: 四の問い", text["site.md"])

    def test_approval_needs_prerequisites_without_a_loop(self):
        def approve(before: str) -> tuple[int, str]:
            self.write("docs/plans/four.md", plan("four", before))
            r = self.run_script("plans.py", "set", "four", "承認")
            return r.returncode, r.stdout
        self.assertEqual(approve("")[0], 1)
        self.assertEqual(approve("> 前提: nowhere\n")[0], 1)
        self.assertEqual(approve("> 前提: three、one\n")[0], 0)
        self.assertEqual(approve("> 前提: なし\n")[0], 0)
        self.write("progress/plans/series.md", SERIES + "| 5 | `five` | a | 五の問い |\n")
        self.write("docs/plans/five.md", plan("five", "> 前提: four\n"))
        code, out = approve("> 前提: five\n")
        self.assertEqual(code, 1)
        self.assertIn("前提が輪になる", out)

    def test_links_do_not_change_what_was_read(self):
        plain = page("t", "規則を使います。")
        self.assertEqual(reader.digest(plain), reader.digest(page("t", "[規則](../a/one.qmd#x)を使います。")))
        self.assertNotEqual(reader.digest(plain), reader.digest(page("t", "[規則](../a/one.qmd#x)も使います。")))


for name in [n for n in dir(Base) if n.startswith("test_")]:      # 土台のテストは test_check.py で走る
    setattr(PageGraphTest, name, None)
del Base

if __name__ == "__main__":
    unittest.main()
