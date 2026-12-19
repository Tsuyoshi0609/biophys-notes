"""terms.py（専門用語の印と索引）のテスト。"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / ".claude" / "scripts"))

import pages  # noqa: E402
import terms  # noqa: E402


def word(ja, yomi, en):
    return {"ja": ja, "yomi": yomi, "en": en}


WORDS = [word("経路", "けいろ", "path"), word("遷移確率", "せんいかくりつ", "transition probability"), word("確率", "かくりつ", "probability"),
         word("k ステップの遷移確率", "けーすてっぷのせんいかくりつ", "k-step transition probability"), word("学習", "がくしゅう", "learning"),
         {"ja": "分子", "en": "molecule"}]      # yomi の無い語は、呼び方だけを決めた語で、索引に載らない
PAGE = """---
title: "題"
---

経路を使う。

## 経路の見出し

並べたものを[**経路**]{.term}と呼びます。

:::: {.claims}
::: {#def-path}
## 経路
畳まれた定義。
:::
::::

この値を[**$k$ ステップの遷移確率**]{.term name="k ステップの遷移確率"}と呼びます。
"""


class Terms(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.words(WORDS)
        for target, value in ((pages, "ROOT"), (terms, "WORDING")):
            new = self.root if value == "ROOT" else self.root / "w.json"
            p = mock.patch.object(target, value, new)
            p.start()
            self.addCleanup(p.stop)

    def words(self, found):
        (self.root / "w.json").write_text(json.dumps({"terms": found}, ensure_ascii=False), encoding="utf-8")

    def found(self, page, nodes=()):
        return [msg for _, msg in terms.problems({"a.qmd": page}, list(nodes))]

    def test_shown_with_english(self):
        self.assertIn("並べたものを**経路**（path）と呼びます。", terms.expand(PAGE))
        self.assertIn("**$k$ ステップの遷移確率**（k-step transition probability）と呼びます。", terms.expand(PAGE))
        self.assertEqual(terms.expand("[**知らない語**]{.term}です"), "**知らない語**です")

    def test_index_in_both_orders(self):
        (self.root / "a.qmd").write_text(PAGE, encoding="utf-8")
        (self.root / "b.qmd").write_text("[**学習**]{.term}と[**確率**]{.term}と[**経路**]{.term}。", encoding="utf-8")
        g = terms.index(["a.qmd", "b.qmd"])
        self.assertEqual([(x["head"], [t["ja"] for t in x["terms"]]) for x in g["ja"]],
                         [("か行", ["学習", "確率", "経路", "k ステップの遷移確率"])])           # 濁点は外して並べる
        self.assertEqual([(x["head"], [t["en"] for t in x["terms"]]) for x in g["en"]],
                         [("K", ["k-step transition probability"]), ("L", ["learning"]), ("P", ["path", "probability"])])
        self.assertEqual(g["en"][2]["terms"][0]["pages"], ["a.qmd", "b.qmd"])
        self.assertNotIn("分子", g["names"])

    def test_kana_order(self):
        self.assertEqual(terms.kana_key("ちゃっぷまんのしき"), "ちやつふまんのしき")
        self.assertEqual(terms.kana_key("けーす"), "けえす")

    def test_good_page(self):
        node = {"name": "経路", "page": "a.qmd"}
        self.assertEqual(self.found(PAGE, [node]), [])

    def test_mark_must_be_in_the_prose(self):
        page = PAGE.replace("畳まれた定義。", "[**遷移確率**]{.term}の定義。").replace("## 経路の見出し", "## [確率]{.term}の見出し")
        self.assertEqual(sum("見出しか畳みの中" in m for m in self.found(page)), 2)

    def test_claim_without_prose_definition(self):
        page = PAGE.replace("[**経路**]{.term}", "**経路**")
        msgs = self.found(page, [{"name": "経路", "page": "a.qmd"}])
        self.assertTrue(any("主張に置いているのに" in m for m in msgs))
        self.assertTrue(any("使っているのに" in m for m in msgs))

    def test_used_term_inside_longer_term_is_not_counted(self):
        self.assertFalse(any("「遷移確率」" in m or "「確率」" in m for m in self.found("k ステップの遷移確率を使う。")))
        self.assertTrue(any("「遷移確率」" in m for m in self.found("遷移確率を使う。")))

    def test_twice_and_unknown(self):
        msgs = self.found(PAGE + "\n[**経路**]{.term}と[**知らない語**]{.term}。\n")
        self.assertTrue(any("2 つある" in m for m in msgs) and any("辞書に無い" in m for m in msgs))

    def test_dictionary(self):
        self.words([word("甲", "コウ", "a b"), word("乙", "おつ", "A-B"), word("丙", "へい", "")])
        msgs = self.found("")
        self.assertTrue(any("ひらがな" in m for m in msgs) and any("重なる" in m for m in msgs) and any("en が無い" in m for m in msgs))

    def test_names_without_a_mark(self):
        lines = ["これを**甲**と呼びます。", "それを**乙**（otsu）と呼びます。", "先に**乙**と呼びました。", "これは**独立**だと言います。"]
        self.assertEqual(terms.unmarked(lines), [(1, "甲"), (4, "独立")])


if __name__ == "__main__":
    unittest.main()
