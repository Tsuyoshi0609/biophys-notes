"""reading_paths.py のテスト: 公開したページだけがリンクになり、消し忘れ・題の抜け・依存に合わない順が見つかる。"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import page_graph  # noqa: E402
import pages  # noqa: E402
import reading_paths  # noqa: E402

QUARTO = "book:\n  chapters:\n    - index.qmd\n    - part: a/index.qmd\n      chapters:\n        - a/one.qmd\n        - a/two.qmd\n"


class ReadingPathsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.write("_quarto.yml", QUARTO)
        self.write("a/one.qmd", '---\ntitle: "一つめ"\n---\n')
        self.write("a/two.qmd", '---\ntitle: "二つめ"\ndraft: true\n---\n')
        self.write("graph.toml", '[one]\n\n[two]\n\n[[two.needs]]\npage = "one"\nwhat = "x"\nquote = "x"\nwhy = "x"\n')
        for target, name, value in ((pages, "ROOT", self.root), (page_graph, "RECORD", self.root / "graph.toml"),
                                    (reading_paths, "SOURCE", self.root / "paths.toml")):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

    def write(self, name, text):
        (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / name).write_text(text, encoding="utf-8")

    def paths(self, titles, order):
        self.write("paths.toml", f"[titles]\n{titles}\n[[path]]\nname = \"道\"\ngoal = \"何か\"\nsteps = {[[n, 'なぜか'] for n in order]}\n")

    def test_only_published_pages_are_linked(self):
        self.paths('two = "仮の題"\nthree = "三つめ"\n', ["one", "two", "three"])
        self.assertEqual(reading_paths.problems(), [])
        got = reading_paths.index()[0]
        self.assertEqual((len(got["steps"]), got["done"]), (3, 1))
        self.assertEqual([(x["title"], x.get("page")) for x in got["steps"]], [("一つめ", "a/one.qmd"), ("仮の題", None), ("三つめ", None)])

    def test_publishing_a_page_asks_to_drop_its_title(self):
        self.paths('two = "仮の題"\n', ["one", "two"])
        self.write("a/two.qmd", '---\ntitle: "二つめ"\n---\n')
        self.assertEqual(len(reading_paths.problems()), 1)
        self.assertIn("[titles] の two は公開した", reading_paths.problems()[0])
        self.assertEqual(reading_paths.index()[0]["steps"][1], {"ask": "なぜか", "title": "二つめ", "page": "a/two.qmd"})

    def test_wrong_order_missing_title_and_repeats_are_found(self):
        self.paths('two = "仮の題"\nfour = "使わない"\n', ["two", "one", "one", "three"])
        found = "\n".join(reading_paths.problems())
        for part in ("two の前に、それが依る one", "one が 2 回ある", "three は公開したページでなく", "four は、どの道にも無い"):
            self.assertIn(part, found)

    def test_a_need_outside_the_path_is_not_asked_for(self):
        # 前提をさかのぼって足させると、道が、その道に要らないページで埋まる
        self.paths('two = "仮の題"\n', ["two"])
        self.assertEqual(reading_paths.problems(), [])

    def test_no_file_means_no_paths(self):
        self.assertEqual((reading_paths.index(), reading_paths.problems()), ([], []))


if __name__ == "__main__":
    unittest.main()
