"""read_along.py（1 画面ずつ読ませる・深刻さを決めさせる）のテスト。claude の代わりに、決まった答えを返す偽物を使う。"""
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
for i, line in enumerate(sys.stdin, 1):
    text = json.loads(line)["message"]["content"]
    bad = i == int(os.environ.get("BAD", "0"))
    seen = " ".join(sorted(n for n in os.listdir(".") if n.endswith((".png", ".md"))))
    print(json.dumps({{"type": "assistant"}}))
    print(json.dumps({{"type": "result", "is_error": False, "result": "API Error: x" if bad else f"見えた: {{seen}}" + (" 既知" if "既知の事" in text else "")}}), flush=True)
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

    def tearDown(self):
        self.dir.cleanup()

    def run_script(self, *args: str, bad: int = 0) -> subprocess.CompletedProcess:
        env = {**os.environ, "PATH": f"{self.root / 'bin'}:{os.environ['PATH']}", "BAD": str(bad)}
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

    def test_judge_gets_only_the_criterion_reports_and_screens(self):
        report = self.root / "r.md"
        report.write_text("報告", encoding="utf-8")
        r = self.run_script("judge", str(self.shots), str(self.root / "out"), "既知の事", str(report))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("見えた: pc-01.png pc-02.png report-1.md severity.md 既知", (self.root / "out" / "verdict.md").read_text(encoding="utf-8"))

    def test_does_not_mix_with_an_earlier_record(self):
        (self.root / "out").mkdir()
        (self.root / "out" / "report.md").write_text("前の記録", encoding="utf-8")
        self.assertNotEqual(self.run_script("read", str(self.shots), str(self.root / "out"), "x").returncode, 0)

    def test_briefs_have_their_slots(self):
        briefs = REPO / ".claude" / "skills" / "lesson-review"
        self.assertIn("@KNOWN@", (briefs / "brief-along.md").read_text(encoding="utf-8"))
        for slot in ("@KNOWN@", "@REPORTS@", "@SHOTS@"):
            self.assertIn(slot, (briefs / "brief-judge.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
