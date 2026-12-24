"""read_along.py（1 画面ずつ読ませる・余分を見させる・版を読み比べさせる・版を分解させる）のテスト。claude の代わりに、決まった答えを返す偽物を使う。"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / ".claude" / "scripts" / "read_along.py"
FAKE = '''#!{python}
import json, os, sys
def answer(text):
    if "答え: 差が無い" not in text or os.environ.get("PICK") == "none":
        return ""
    pick, new_is_a = os.environ.get("PICK", "same"), os.path.isdir("A") and open("A/pc-01.png").read() == "new"
    room = os.path.basename(os.getcwd())
    if pick == "same" or (pick == "three" and room == "room-1"):
        return "\\n答え: 差が無い"
    if pick == "half":
        return "\\n答え: A"
    return "\\n答え: " + ("A" if new_is_a else "B")
for i, line in enumerate(sys.stdin, 1):
    text = json.loads(line)["message"]["content"]
    bad = i == int(os.environ.get("BAD", "0"))
    seen = " ".join(sorted(os.path.relpath(os.path.join(d, n), ".") for d, _, names in os.walk(".") for n in names if n.endswith((".png", ".md", "qmd.txt"))))
    bytes_of_a = open("A/pc-01.png").read() if os.path.isdir("A") else ""
    print(json.dumps({{"type": "assistant"}}))
    print(json.dumps({{"type": "result", "is_error": False, "result": "API Error: x" if bad else f"見えた: {{seen}} {{bytes_of_a}}".rstrip() + (" 既知" if "既知の事" in text else "") + answer(text)}}), flush=True)
'''


class ReadAlong(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        fake = self.root / "bin" / "claude"
        fake.parent.mkdir()
        fake.write_text(FAKE.format(python=sys.executable), encoding="utf-8")
        fake.chmod(0o755)
        self.shots = self.root / "shots"
        self.shots.mkdir()
        for name in ("pc-01.png", "pc-02.png", "phone-01.png"):
            (self.shots / name).write_bytes(b"x")
        self.plan = self.root / "plan.md"
        self.plan.write_text("# 題\n\n## 目的\n\n目\n\n## 完成像\n\n完\n\n## 条件\n\n条\n\n## 立ち位置\n\n渡さない\n", encoding="utf-8")

    def tearDown(self):
        self.dir.cleanup()

    def run_script(self, *args: str, bad: int = 0, pick: str = "same") -> subprocess.CompletedProcess:
        env = {**os.environ, "PATH": f"{self.root / 'bin'}:{os.environ['PATH']}", "BAD": str(bad), "PICK": pick}
        return subprocess.run([sys.executable, "-B", str(SCRIPT), *args], capture_output=True, text=True, env=env)

    def test_next_screen_comes_only_after_the_answer(self):
        r = self.run_script("read", str(self.shots), str(self.root / "out"), "既知の事")
        self.assertEqual(r.returncode, 0, r.stderr)
        first, second = (self.root / "out" / "report.md").read_text(encoding="utf-8").split("# pc-02.png")
        self.assertIn("見えた: pc-01.png 既知", first)
        self.assertNotIn("pc-02.png", first)
        self.assertIn("見えた: pc-01.png pc-02.png", second)

    def test_stops_at_an_error_instead_of_reading_on(self):
        r = self.run_script("read", str(self.shots), str(self.root / "out"), "x", bad=1)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("始めからやり直す", r.stderr)
        self.assertEqual((self.root / "out" / "report.md").read_text(encoding="utf-8"), "")

    def test_trim_gets_the_source_and_the_goal(self):
        page = self.root / "p.qmd"
        page.write_text("本文", encoding="utf-8")
        r = self.run_script("trim", str(self.shots), str(self.root / "out"), "既知の事", str(page), str(self.plan))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("見えた: goal.md page-writing.md page.qmd.txt pc-01.png pc-02.png reader.md 既知", (self.root / "out" / "report.md").read_text(encoding="utf-8"))

    def test_better_needs_three_of_four_readers(self):
        new = self.root / "new"
        new.mkdir()
        (new / "pc-01.png").write_bytes(b"new")
        for pick, verdict in (("new", "改善した（新しい版 4"), ("three", "改善した（新しい版 3"), ("half", "改善していない（新しい版 2・基準の版 2"), ("same", "改善していない（新しい版 0")):
            r = self.run_script("better", str(self.shots), str(new), str(self.root / f"out-{pick}"), "既知の事", "受け取りたい事", pick=pick)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(verdict, r.stdout)
        self.assertNotEqual(self.run_script("better", str(self.shots), str(new), str(self.root / "none"), "x", "y", pick="none").returncode, 0)

    def test_dissect_shows_every_version_to_two_readers_in_opposite_orders(self):
        dirs = []
        for name in ("v0", "v1", "v2"):
            d = self.root / name
            d.mkdir()
            (d / "pc-01.png").write_text(name, encoding="utf-8")
            dirs.append(str(d))
        r = self.run_script("dissect", str(self.root / "out"), "既知の事", "受け取りたい事", *dirs)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.root / "out"
        self.assertEqual((out / "versions.txt").read_text(encoding="utf-8").splitlines(), [f"{n}: {d}" for n, d in zip("ABC", dirs)])
        for i in (1, 2):
            self.assertIn("見えた: A/pc-01.png B/pc-01.png C/pc-01.png", (out / f"{i}.md").read_text(encoding="utf-8"))
            self.assertEqual((out / f"room-{i}" / "B" / "pc-01.png").read_text(encoding="utf-8"), "v1")
        self.assertNotEqual(self.run_script("dissect", str(self.root / "one"), "x", "y", dirs[0]).returncode, 0)

    def test_does_not_mix_with_an_earlier_record(self):
        (self.root / "out").mkdir()
        (self.root / "out" / "report.md").write_text("前の記録", encoding="utf-8")
        self.assertNotEqual(self.run_script("read", str(self.shots), str(self.root / "out"), "x").returncode, 0)

    def test_briefs_have_their_slots(self):
        briefs = REPO / ".claude" / "skills" / "lesson-review"
        for name, slots in (("along", ("@KNOWN@",)), ("first", ("@KNOWN@", "@SHOTS@", "@TASKS@")), ("trim", ("@KNOWN@", "@SHOTS@")), ("check", ("@KNOWN@", "@SHOTS@")), ("better", ("@KNOWN@", "@GOAL@", "@A@", "@B@")), ("dissect", ("@KNOWN@", "@GOAL@", "@VERSIONS@")),
                              ("plan", ("@KNOWN@", "@REFS@")), ("recast", ("@KNOWN@", "@RULES@"))):
            for slot in slots:
                self.assertIn(slot, (briefs / f"brief-{name}.md").read_text(encoding="utf-8"))

    def test_the_comparing_briefs_do_not_hint_at_which_version_is_new(self):
        text = "".join((REPO / ".claude" / "skills" / "lesson-review" / f"brief-{n}.md").read_text(encoding="utf-8") for n in ("better", "check", "dissect"))
        for word in ("新しい版", "前の版", "直した版", "改善"):
            self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
