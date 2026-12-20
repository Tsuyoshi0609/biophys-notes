"""まっさらな LLM に、ページを 1 画面ずつ読ませ、別のまっさらな LLM に、直すことを求めるものを決めさせる（スキル lesson-review）。

    .venv/bin/python .claude/scripts/read_along.py read  <画像のフォルダ> <出力のフォルダ> "<読む人が知っていること>"
    .venv/bin/python .claude/scripts/read_along.py judge <画像のフォルダ> <出力のフォルダ> "<読む人が知っていること>" <報告>...

read:  page_images.mjs が作った pc-*.png を 1 枚ずつフォルダに置き、その画面について書き終えてから次を渡す。出力は <出力>/report.md
judge: severity.md・報告・全部の画面だけを渡し、求めるもの・残すもの・迷ったものに分けさせる。出力は <出力>/verdict.md
依頼文は .claude/skills/lesson-review/ の brief-along.md と brief-judge.md。会話・決まり・メモリは渡らない（--safe-mode）。
claude が誤りを返したら、そこで止まる。依頼が届いていない相手に続きを読ませると、読んだ人の記録に見える別のものができるので、始めからやり直す。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRIEFS = ROOT / ".claude" / "skills" / "lesson-review"
CLAUDE = ["claude", "-p", "--safe-mode", "--strict-mcp-config", "--tools", "Read", "--allowedTools", "Read", "--no-session-persistence",
          "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"]


def empty(folder: Path) -> Path:
    if folder.exists() and any(folder.iterdir()):
        sys.exit(f"空でないフォルダ: {folder}（前の記録と混ざるので、新しいフォルダを使う）")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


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


def read(shots: list[Path], out: Path, known: str) -> None:
    room = empty(out) / "room"
    room.mkdir()
    reader = Reader(room, out / "err.txt")
    with open(out / "report.md", "w", encoding="utf-8") as f:
        for i, shot in enumerate(shots):
            shutil.copy(shot, room)
            text = (BRIEFS / "brief-along.md").read_text(encoding="utf-8").replace("@KNOWN@", known) + "\n\n最初" if i == 0 else "次"
            last = "これが最後の画面です。" if i == len(shots) - 1 else ""
            f.write(f"# {shot.name}\n\n{reader.ask(f'{text}の画面は `{shot.name}` です。{last}')}\n\n")
            f.flush()
    reader.close()


def judge(shots: list[Path], out: Path, known: str, reports: list[Path]) -> None:
    names = [f"report-{i}.md" for i in range(1, len(reports) + 1)]
    empty(out)
    for source, name in [(ROOT / ".claude/rules/severity.md", "severity.md"), *zip(reports, names), *((s, s.name) for s in shots)]:
        shutil.copy(source, out / name)
    brief = (BRIEFS / "brief-judge.md").read_text(encoding="utf-8").replace("@KNOWN@", known)
    brief = brief.replace("@REPORTS@", "・".join(f"`{n}`" for n in names)).replace("@SHOTS@", f"`{shots[0].name}` から `{shots[-1].name}`")
    reader = Reader(out, out / "err.txt")
    (out / "verdict.md").write_text(reader.ask(brief) + "\n", encoding="utf-8")
    reader.close()


def main(argv: list[str]) -> None:
    if len(argv) < 4 or argv[0] not in ("read", "judge") or (argv[0] == "judge") != (len(argv) > 4):
        sys.exit(__doc__)
    shots = sorted(Path(argv[1]).glob("pc-*.png"))
    if not shots:
        sys.exit(f"pc-*.png が無い: {argv[1]}（先に page_images.mjs を打つ）")
    out = Path(argv[2])
    if argv[0] == "read":
        read(shots, out, argv[3])
    else:
        judge(shots, out, argv[3], [Path(a) for a in argv[4:]])
    print(out / ("report.md" if argv[0] == "read" else "verdict.md"))


if __name__ == "__main__":
    main(sys.argv[1:])
