"""まっさらな LLM に、ページを読ませ、直すことを求めるものを決めさせ、直す前と後の版を読み比べさせる（スキル lesson-review）。

    .venv/bin/python .claude/scripts/read_along.py read  <画像のフォルダ> <出力のフォルダ> "<読む人が知っていること>"
    .venv/bin/python .claude/scripts/read_along.py trace <画像のフォルダ> <出力のフォルダ> "<読む人が知っていること>"
    .venv/bin/python .claude/scripts/read_along.py trim  <画像のフォルダ> <出力のフォルダ> "<読む人が知っていること>" <ページの qmd> <構成案>
    .venv/bin/python .claude/scripts/read_along.py judge <画像のフォルダ> <出力のフォルダ> "<読む人が知っていること>" <構成案> <報告>...
    .venv/bin/python .claude/scripts/read_along.py pair  <前の版の画像> <直した版の画像> <出力のフォルダ> "<読む人が知っていること>" "<受け取りたいこと>"
    .venv/bin/python .claude/scripts/read_along.py better <基準の版の画像> <新しい版の画像> <出力のフォルダ> "<読む人が知っていること>" "<受け取りたいこと>"

read:  page_images.mjs が作った pc-*.png を 1 枚ずつフォルダに置き、その画面について書き終えてから次を渡す。出力は <出力>/report.md
trace: read と同じ渡し方で、ページが何をどの順で渡し、どこで渡していないものを使うか（理解の積み上がり）を記録させる。出力は <出力>/report.md
trim:  要らない説明・小さくできる説明だけを見させる。渡すのは reader.md・page-writing.md・構成案の目的と完成像と条件・画面・元のファイル。出力は <出力>/report.md
judge: reader.md・checks.md・構成案の目的と完成像と条件・報告（trim と trace のものも）・全部の画面を渡し、読む人の困りごとを、軽いものまで落とさずに、症状・原因・重さの一覧にさせる。出力は <出力>/verdict.md
pair:  2 人に、版の順を入れ替えて、どちらが新しいかを言わずに読み比べさせ、部品ごとの強みと弱みを書かせる。出力は <出力>/1.md（A が前の版）と 2.md（A が直した版）
better: 4 人（2 人ずつ、版の順を入れ替える）に、どちらが新しいかを言わずに、友人に渡すほうを選ばせる。3 人以上が新しい版なら「改善した」。ほかは「改善していない」。出力は <出力>/1.md〜4.md と verdict.txt
依頼文は .claude/skills/lesson-review/ の brief-*.md。会話・決まり・メモリは渡らない（--safe-mode）。
claude が誤りを返したら、そこで止まる。依頼が届いていない相手に続きを読ませると、読んだ人の記録に見える別のものができるので、始めからやり直す。
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRIEFS = ROOT / ".claude" / "skills" / "lesson-review"
READER = ROOT / ".claude" / "rules" / "reader.md"
WRITING = ROOT / ".claude" / "guides" / "page-writing.md"
CLAUDE = ["claude", "-p", "--safe-mode", "--strict-mcp-config", "--tools", "Read", "--allowedTools", "Read", "--no-session-persistence",
          "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"]


def empty(folder: Path) -> Path:
    if folder.exists() and any(folder.iterdir()):
        sys.exit(f"空でないフォルダ: {folder}（前の記録と混ざるので、新しいフォルダを使う）")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def screens(folder: str) -> list[Path]:
    shots = sorted(Path(folder).glob("pc-*.png"))
    if not shots:
        sys.exit(f"pc-*.png が無い: {folder}（先に page_images.mjs を打つ）")
    return shots


def span(shots: list[Path], folder: str = "") -> str:
    return f"`{folder}{shots[0].name}` から `{folder}{shots[-1].name}`"


def goal(plan: Path) -> str:
    """構成案の目的・完成像・条件。説明の良し悪しを決めるのに要る所だけを渡す。"""
    parts = re.findall(r"^## (?:目的|完成像|条件)\n.*?(?=^## |\Z)", plan.read_text(encoding="utf-8"), re.S | re.M)
    if not parts:
        sys.exit(f"目的・完成像・条件が無い: {plan}")
    return "".join(parts)


def brief(name: str, **slots: str) -> str:
    text = (BRIEFS / f"brief-{name}.md").read_text(encoding="utf-8")
    for slot, value in slots.items():
        text = text.replace(f"@{slot}@", value)
    return text


class Reader:
    """1 人の相手。送った文に答え終えるまで待つ。"""

    def __init__(self, room: Path, log: Path):
        self.p = subprocess.Popen(CLAUDE, cwd=room, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(log, "w"), text=True)

    def ask(self, text: str) -> str:
        self.p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n")
        self.p.stdin.flush()
        for line in self.p.stdout:
            m = json.loads(line)
            if m.get("type") == "result":
                answer = str(m.get("result", ""))
                if m.get("is_error") or not answer or answer.startswith("API Error"):
                    self.p.kill()
                    sys.exit(f"止まった。新しい相手で、始めからやり直す: {answer or m}")
                return answer
        sys.exit("答え終える前に、claude が終わった")

    def close(self) -> None:
        self.p.stdin.close()
        self.p.wait()


def once(room: Path, text: str, report: Path) -> Path:
    reader = Reader(room, report.with_suffix(".err.txt"))
    report.write_text(reader.ask(text) + "\n", encoding="utf-8")
    reader.close()
    return report


def read(shots: list[Path], out: Path, known: str, name: str = "along") -> Path:
    room = empty(out) / "room"
    room.mkdir()
    reader = Reader(room, out / "err.txt")
    with open(out / "report.md", "w", encoding="utf-8") as f:
        for i, shot in enumerate(shots):
            shutil.copy(shot, room)
            text = brief(name, KNOWN=known) + "\n\n最初" if i == 0 else "次"
            last = "これが最後の画面です。" if i == len(shots) - 1 else ""
            f.write(f"# {shot.name}\n\n{reader.ask(f'{text}の画面は `{shot.name}` です。{last}')}\n\n")
            f.flush()
    reader.close()
    return out / "report.md"


def trim(shots: list[Path], out: Path, known: str, page: Path, plan: Path) -> Path:
    empty(out)
    rules = [(READER, READER.name), (WRITING, WRITING.name)]
    for source, name in [*rules, (page, "page.qmd.txt"), *((s, s.name) for s in shots)]:
        shutil.copy(source, out / name)
    (out / "goal.md").write_text(goal(plan), encoding="utf-8")
    return once(out, brief("trim", KNOWN=known, SHOTS=span(shots)), out / "report.md")


def judge(shots: list[Path], out: Path, known: str, plan: Path, reports: list[Path]) -> Path:
    names = [f"report-{i}.md" for i in range(1, len(reports) + 1)]
    empty(out)
    rules = [(READER, READER.name), (BRIEFS / "checks.md", "checks.md")]
    for source, name in [*rules, *zip(reports, names), *((s, s.name) for s in shots)]:
        shutil.copy(source, out / name)
    (out / "goal.md").write_text(goal(plan), encoding="utf-8")
    return once(out, brief("judge", KNOWN=known, REPORTS="・".join(f"`{n}`" for n in names), SHOTS=span(shots)), out / "verdict.md")


def pair(before: list[Path], after: list[Path], out: Path, known: str, want: str) -> Path:
    empty(out)

    def one(name: str, a: list[Path], b: list[Path]) -> Path:
        room = out / f"room-{name}"
        for label, shots in (("A", a), ("B", b)):
            (room / label).mkdir(parents=True)
            for s in shots:
                shutil.copy(s, room / label)
        return once(room, brief("pair", KNOWN=known, GOAL=want, A=span(a, "A/"), B=span(b, "B/")), out / f"{name}.md")

    with ThreadPoolExecutor(2) as pool:
        for job in [pool.submit(one, "1", before, after), pool.submit(one, "2", after, before)]:
            job.result()
    return out


def better(base: list[Path], new: list[Path], out: Path, known: str, want: str) -> Path:
    """新しい版が、基準の版より良くなったか。1・3 人めは A が基準の版、2・4 人めは A が新しい版。"""
    empty(out)

    def one(i: int) -> str:
        a, b = (base, new) if i % 2 else (new, base)
        room = out / f"room-{i}"
        for label, shots in (("A", a), ("B", b)):
            (room / label).mkdir(parents=True)
            for s in shots:
                shutil.copy(s, room / label)
        text = once(room, brief("better", KNOWN=known, GOAL=want, A=span(a, "A/"), B=span(b, "B/")), out / f"{i}.md").read_text(encoding="utf-8")
        found = re.findall(r"^\W*答え[:：]\s*(A|B|差が無い)\W*$", text, re.M)
        if not found:
            sys.exit(f"答えの行が無い: {out / f'{i}.md'}（新しいフォルダで、始めからやり直す）")
        return "差が無い" if found[-1] == "差が無い" else "新しい版" if (found[-1] == "B") == bool(i % 2) else "基準の版"

    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(one, range(1, 5)))
    won = answers.count("新しい版")
    verdict = "改善した" if won >= 3 else "改善していない"
    (out / "verdict.txt").write_text(f"{verdict}（新しい版 {won}・基準の版 {answers.count('基準の版')}・差が無い {answers.count('差が無い')}）\n", encoding="utf-8")
    return out / "verdict.txt"


def main(argv: list[str]) -> None:
    sizes = {"read": range(4, 5), "trace": range(4, 5), "trim": range(6, 7), "judge": range(6, 99), "pair": range(6, 7), "better": range(6, 7)}
    if not argv or len(argv) not in sizes.get(argv[0], ()):
        sys.exit(__doc__)
    cmd, shots = argv[0], screens(argv[1])
    if cmd in ("read", "trace"):
        done = read(shots, Path(argv[2]), argv[3], "along" if cmd == "read" else "trace")
    elif cmd == "trim":
        done = trim(shots, Path(argv[2]), argv[3], Path(argv[4]), Path(argv[5]))
    elif cmd == "judge":
        done = judge(shots, Path(argv[2]), argv[3], Path(argv[4]), [Path(a) for a in argv[5:]])
    elif cmd == "better":
        done = better(shots, screens(argv[2]), Path(argv[3]), argv[4], argv[5])
        print(done.read_text(encoding="utf-8").strip())
    else:
        done = pair(shots, screens(argv[2]), Path(argv[3]), argv[4], argv[5])
    print(done)


if __name__ == "__main__":
    main(sys.argv[1:])
