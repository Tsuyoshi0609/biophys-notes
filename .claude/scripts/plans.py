"""構成案（_plans/<名前>.md）の状態を見る・進める、learn-it への依頼文を作る。

    .venv/bin/python .claude/scripts/plans.py status
    .venv/bin/python .claude/scripts/plans.py brief <名前>
    .venv/bin/python .claude/scripts/plans.py set <名前> <状態> [--material <題のフォルダ>]

  status  構成案の一覧（段・名前・状態・材料）。_plans/series.md の順
  brief   learn-it への依頼文を _plans/<名前>.brief.md に書き、そのパスを返す。
          構成案のうち learn-it に渡す欄（問い・結論・節・通しの例・関連する話題・言及すべき内容・learn-it の見直し）だけを抜き出す。
          立ち位置・確認の記録・サイトのことは渡さない（learn-it は文脈なしで題そのものを説明する）
  set     状態を進める（案 → 承認 → 材料 → 下書き → 公開）。--material で learn-it の題のフォルダを記録する
標準出力の最後の行は JSON。決まりは .claude/rules/structure.md、手順は .claude/skills/lesson/SKILL.md。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLANS = ROOT / "_plans"
STATES = ["案", "承認", "材料", "下書き", "公開"]
TO_LEARN_IT = ["問い", "結論", "節", "通しの例", "関連する話題", "言及すべき内容", "learn-it の見直し"]
NOTATION = "~/biophys-notes/notation/notation.toml"
SAVE_TO = "~/biophys-notes/_lessons"


class Stop(Exception):
    pass


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False))


def parse(path: Path) -> dict:
    """題・頭の欄（> 名前: …）・## の節。HTML のコメントは捨てる。"""
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)
    title, meta, sec, cur = "", {}, {}, None
    for line in text.splitlines():
        if not title and line.startswith("# "):
            title = line[2:].strip()
            continue
        m = re.match(r"^>\s*([^:：]+)[:：]\s*(.*)$", line)
        if m and cur is None:
            meta[m.group(1).strip()] = m.group(2).strip()
            continue
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1)
            sec[cur] = []
        elif cur is not None:
            sec[cur].append(line)
    return {"title": title, "meta": meta, "sections": {k: "\n".join(v).strip() for k, v in sec.items()}}


def plan_path(name: str) -> Path:
    p = PLANS / f"{name}.md"
    if not p.is_file():
        raise Stop(f"{p.relative_to(ROOT)} が無い（/lesson plan で作る）")
    return p


def series_order() -> list:
    s = PLANS / "series.md"
    return re.findall(r"`([a-z0-9][a-z0-9-]*)`", s.read_text(encoding="utf-8")) if s.is_file() else []


def ubf_note() -> str:
    """通しの例（U/B/F）の値。examples/ubf.py から作る（値を手で書き写さない）。"""
    sys.path.insert(0, str(ROOT))
    from examples import ubf  # noqa: E402
    row = lambda r: "(" + ", ".join(str(x) for x in r) + ")"  # noqa: E731
    return ("通しの例は 3 状態のマルコフ連鎖: ほどけ U・境界 B・折りたたみ F（この順に状態 1・2・3）。遷移行列（行が今の状態、列が次の状態）は "
            + ", ".join(row(r) for r in ubf.P) + "、定常分布は " + row(ubf.PI) + "、固有値は " + ", ".join(str(x) for x in ubf.EIGENVALUES)
            + "。U と F の間には直接の遷移が無い。数は分数のまま計算して確かめる。")


def brief(name: str) -> dict:
    plan = parse(plan_path(name))
    meta, sec = plan["meta"], plan["sections"]
    if meta.get("状態") not in ("承認", "材料"):
        raise Stop(f"{name} の状態は「{meta.get('状態')}」。利用者が構成案を確かめて「承認」にしてから learn-it に回す")
    fmt = meta.get("learn-it", "text").split()[0]
    body = [f"# {plan['title']}", ""]
    for h in TO_LEARN_IT:
        if sec.get(h):
            body += [f"## {h}", "", sec[h], ""]
    if re.search(r"U/B/F|ほどけ|境界|折りたたみ", sec.get("通しの例", "")):
        body += ["## 通しの例の値", "", ubf_note(), ""]
    request = [
        f"/learn-it {plan['title']}",
        "",
        "次の構成に沿って説明を作ってください。",
        "",
        f"- slug: {name}",
        f"- format: {fmt}",
        "- reads: formula（主線を式で運ぶ）",
        f"- notation: {NOTATION}（表にある量は表のマクロで書く。表に無い量は使ってよいが、何を表すかを初出で書く）",
        f"- save_to: {SAVE_TO}",
        "- core.md の「要点」は、下の「節」の順に 1 節 1 項目で書く。各項目に、その節の目標・結果・結果を支える式を入れる",
        "- 定義・定理は「定義（名前）: …」「定理（名前）: … 証明: …」の形で書き、証明の各段で、どの定義・式から出たかを名指しする",
        "- core.md の「確かめの問い」は、下の各節の確かめの問いを使い、答えを付ける",
        "- 専門用語は言い換えずに使い、初出で定義する",
        "- 例の数は計算で確かめ、分数のまま書く",
        "",
        "---",
        "",
    ] + body
    out = PLANS / f"{name}.brief.md"
    out.write_text("\n".join(request).rstrip() + "\n", encoding="utf-8")
    return {"status": 0, "brief": str(out.relative_to(ROOT)), "format": fmt, "chars": len("\n".join(request))}


def set_state(name: str, state: str, material: str | None) -> dict:
    if state not in STATES:
        raise Stop(f"状態は {'・'.join(STATES)} のどれか")
    p = plan_path(name)
    text = p.read_text(encoding="utf-8")
    text, n = re.subn(r"(?m)^>\s*状態[:：].*$", f"> 状態: {state}", text, count=1)
    if not n:
        raise Stop(f"{p.name} に「> 状態:」の行が無い")
    if material:
        text, n = re.subn(r"(?m)^>\s*材料[:：].*$", f"> 材料: {material}", text, count=1)
        if not n:
            raise Stop(f"{p.name} に「> 材料:」の行が無い")
    p.write_text(text, encoding="utf-8")
    return {"status": 0, "plan": str(p.relative_to(ROOT)), "state": state}


def status() -> dict:
    order = series_order()
    found = sorted(q.stem for q in PLANS.glob("*.md") if not q.name.startswith("_") and q.stem != "series"
                   and not q.name.endswith(".brief.md"))
    rows = []
    for name in order + [n for n in found if n not in order]:
        q = PLANS / f"{name}.md"
        if q.is_file():
            m = parse(q)["meta"]
            rows.append({"name": name, "stage": m.get("段", ""), "state": m.get("状態", ""), "material": m.get("材料", "なし")})
        else:
            rows.append({"name": name, "stage": "", "state": "未着手", "material": "なし"})
    for r in rows:
        print(f"{r['stage']:>2}  {r['name']:<28} {r['state']:<4} {r['material']}", file=sys.stderr)
    return {"status": 0, "plans": rows}


def main() -> int:
    args = sys.argv[1:]
    try:
        if args[:1] == ["status"]:
            emit(status())
        elif args[:1] == ["brief"] and len(args) == 2:
            emit(brief(args[1]))
        elif args[:1] == ["set"] and len(args) >= 3:
            material = args[args.index("--material") + 1] if "--material" in args else None
            emit(set_state(args[1], args[2], material))
        else:
            print(__doc__)
            return 2
    except Stop as e:
        emit({"status": 1, "error": str(e)})
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
