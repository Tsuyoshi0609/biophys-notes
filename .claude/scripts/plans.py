"""構成案（docs/plans/<名前>.md）の状態を見る・進める、learn-it への依頼文を作る。

    .venv/bin/python .claude/scripts/plans.py status
    .venv/bin/python .claude/scripts/plans.py brief <名前>
    .venv/bin/python .claude/scripts/plans.py set <名前> <状態> [--material <題のフォルダ>]
    .venv/bin/python .claude/scripts/plans.py facts <名前>

  status  構成案の一覧（段・名前・状態・材料）。progress/plans/series.md の順
  brief   learn-it への依頼文を docs/lessons/<名前>.brief.md（経過ファイル）に書き、そのパスを返す。
          渡すのは構成案の 目的・芯・完成像・約束・条件・見直し と、固定する線だけ。説明の構成は頼まれた側が決める（.claude/guides/rules.md）。
          芯から導けること・述べるなら誤ってはいけないことは渡さない（渡した行は、説明することとして扱われる）。読み手に渡す。
          立ち位置・サイトのことは渡さない（learn-it は文脈なしで題そのものを説明する）
  facts   正しさと前提を確かめる読み手に渡す事実（約束・条件・述べるなら誤ってはいけないこと）を標準出力に書く
  set     状態を進める（案 → 承認 → 材料 → 下書き → 公開）。--material で learn-it の題のフォルダを記録する。
          承認では、「> 前提:」（読むのに要るページ）を足してもページの依存に輪ができないことを確かめる（.claude/guides/page-deps.md）
標準出力の最後の行は JSON。決まりは .claude/guides/page-format.md・rules.md。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLANS = ROOT / "docs" / "plans"
SERIES = ROOT / "progress" / "plans" / "series.md"
LESSONS = ROOT / "docs" / "lessons"
STATES = ["案", "承認", "材料", "下書き", "公開"]
GUARD = "述べるなら誤ってはいけないこと"     # 説明を作る側に渡すと、守るための説明が本文に載る。確かめる読み手にだけ渡す
DERIVED = "芯から導けること"                 # 説明を作る側に渡すと、帰結の説明が芯の説明を押しのける。初めて読む人に当てはめさせる
PROMISE = "約束"                             # 後のページが参照する定義と事実。主張として置けばよく、本文で説明する理由にはならない
TO_LEARN_IT = ["目的", "芯", "完成像", PROMISE, "条件", "見直し"]
TO_CHECKER = [PROMISE, "条件", GUARD]
REQUIRED = ["目的", "芯", "完成像", "条件"]
NOTES = {PROMISE: "ここに書いた定義と事実は、後で参照されるので、主張として正しく述べ、証明を添えてください。証明は読む流れから外して畳んでかまいません。"
                  "本文で説明するのは、芯へ向かうのに要る分だけでかまいません。"}
# 固定する線。作り方の指定（節の数・要点の形・問いの文面）は足さない
LINE_PLACE = "置き場所: slug は {name}、save_to は {save_to}"
LINE_NOTATION = "記号: {notation} の表にある量は、表のマクロで書く。表に無い量は使ってよいが、何を表すかを初めて出る所で書く"
LINES = [
    "文体: です・ます",
    "数の根拠: 数・式・図の値は計算で確かめる。読む人に見せる数は、大きさがひと目で比べられる短い小数で書く（比や分数の形そのものが主題のときのほかは、分数で見せない）",
    "用語: 専門用語は言い換えずに使い、初めて出る所で定義する。分かりやすくする言葉は、用語の代わりにせず、後に足す",
    "解釈: 「芯」の欄の見方（分かっている人が、その対象を頭の中で持っている形）へ、読む人が払う手間のいちばん小さい道筋で着く。説明の手段は、複数の道筋を比べて選ぶ。表に出すのは、出発点と、意味を読み取れる形の結果で、間の変形は畳む",
    "積み上げ: 何を先に書くかは自由に決めてよい。読む人は、それより前の文と図だけを持って順に読む。意味の決まらない名前・理由の来ていない主張・答えを待つ約束・目的の分からない操作を、読む人が気にせずに次へ進めるだけしか抱えさせない。"
    "冒頭を読み終えた人が、知りたい問いを持ち、まだ何も抱え込んでいないようにし、約束や条件は答える所で言う。手段・操作・式変形の前に、それが答える問いを置き、前に渡したことだけからその一手を思いつけるようにする。"
    "冒頭の問いは、この説明の中身を知らない人が自分から言い出せるものにする。完成像と条件に書いた事実を、読む人に見せる前に、問いや逆説の前提にしない",
    "定理: 定理の文と証明の 2 つの塊で扱わず、前提・一言で言える解釈・いちばん単純な例か図での振る舞い・主張の輪郭・なぜそうなるかの芯（分かっている人が頭の中で持っている理解の形）に分けて編む。省く・折りたたむのは、厳密な文と途中の計算だけにする",
    "関係や性質を言う文: 何の量について、何を固定し、何を変え、何と何を比べると、どうなるかまで書く。1 文に詰めず、続く 2〜3 文に分ける。"
    "前後や順を言うときは、起点とそれぞれの位置の呼び名を始めに 1 つに決め、途中で呼び替えない。図や表の中の位置を主語にせず、そこに示した量と条件を主語にする",
    "役と重さ: 読む人は、読む前に面を眺め、どこを深く読むかを決める。知りたいこと・前提・手順・理由・補足が、同じ形の文で続かないようにし、眺めただけで、どれが要で、どれを後回しにしてよいかが分かるようにする。"
    "形を変えても、理由のつながり・成り立つ条件・数を何から求めたかは落とさない。どこも目立たせると、要が埋もれる",
    "載せるもの: どの節・例・表も、読む人の問いに答えるか、完成像に届くために要るものだけにする。例外を先回りして防ぐ説明、分類をすべて埋める説明、済んだ結論をもう一度見せる説明は、正しくても、読む人の足を止める。"
    "例外の説明が要ると感じたら、それを呼んだ前の言い方を直せば済まないかを先に見る。言い切る範囲・理由・初めての人の足場は落とさない",
    "2 つの意味に読める言葉: 繰り返し使う言葉が、説明の中のほかの用語や、読む人の分野の言葉と紛れないかを確かめる。紛れるなら、指すものが 1 つに決まる言葉に替える",
    "立ち位置: 新しい概念ごとに、なぜ要るか、定義・仮定・前のものから出る結果・前のものの言い換え・例のどれか、何から出るかを言い、芯の主張を式 1 つと成り立つ範囲でまとめる。例の数で見たことと、いつも成り立つことを分ける",
    "導出: 定義・定理・証明だけでなく、本文・表・図のすべての数と式について、使った値・使った式・その式を使ってよい理由を、結果より前に見せる。結論の解釈は、扱う対象・操作・前提・言葉の意味がそろっていれば、根拠より先に言ってよい。"
    "途中の段は省いてよいが、この 3 つは省かず、折りたたみの中だけにも置かない。例として決めた値か、計算した値かも言う",
    "表現の形: 文・表・箇条書き・別行の式・図・動画のどれで書くかは、その情報の中の関係（順と因果・軸のある対比・並列の対応・計算と構造・配置・時間の変化）と、"
    "読む人がそれで何をするか（筋を追う・見比べる・対応を引く・計算を辿る・全体をつかむ）で決める。文は因果を運ぶ所に使い、見比べ・対応・計算を文に埋めない。"
    "表のセルには見比べる値と短い語だけを入れ、計算や行列の形は式か図で見せる。削っても理解の速さと誤解の率がほとんど変わらないものは入れない",
    "触れる部品: 1 つの部品は、読む人が何を動かして何に気づくかを 1 つだけ持ち、それを部品の前の文で言う。値は数を打たせず、量の絵（棒・点）を直接引いて変える。"
    "結果は数の列でなく絵（棒・時間に沿った変化のグラフ）で見せる。満たしているかどうかは記号（✓・✗）と短い言葉で示す。図と部品は白黒にせず、色は要素の働き（骨格・主役・能動／器・領域・前提／差分・例外・着地）で選び、"
    "同じものはどこでも同じ色で描く",
]
NOTATION = "~/biophys-notes/notation/notation.toml"
SAVE_TO = "~/biophys-notes/docs/lessons"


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


def prerequisites(meta: dict) -> list:
    """「> 前提:」に書いた、読むのに要るページの名前。"""
    return re.findall(r"[a-z0-9][a-z0-9-]*", meta.get("前提", ""))


def check_prerequisites(name: str) -> None:
    """承認の前に、前提が書いてあり、知っているページを指し、足しても輪ができないことを確かめる。"""
    import page_graph  # noqa: E402  page_graph がこのファイルを読むので、使う時に読む
    meta = parse(plan_path(name))["meta"]
    if not meta.get("前提") or "<" in meta["前提"]:
        raise Stop(f"{name} の構成案に「> 前提:」が無い（読むのに要るページの名前。無ければ「なし」）")
    try:
        lost = [p for p in prerequisites(meta) if p not in page_graph.names()]
        rings = [r for r in page_graph.loops(page_graph.edges()) if name in r]
    except page_graph.Stop as e:
        raise Stop(f"ページの依存の記録が読めない: {e}")
    if lost:
        raise Stop(f"{name} の前提 {'・'.join(lost)} が、ページの並び（progress/plans/series.md）にも構成案にも無い")
    if rings:
        raise Stop("前提が輪になる: " + "、".join(" → ".join(r) for r in rings) + "（.claude/guides/page-deps.md）")


def plan_path(name: str) -> Path:
    p = PLANS / f"{name}.md"
    if not p.is_file():
        raise Stop(f"{p.relative_to(ROOT)} が無い（lesson-plan で作る）")
    return p


def series_order() -> list:
    return re.findall(r"`([a-z0-9][a-z0-9-]*)`", SERIES.read_text(encoding="utf-8")) if SERIES.is_file() else []


def ubf_note() -> str:
    """例に使う 3 状態（U/B/F）の値。examples/ubf.py から作る（値を手で書き写さない）。"""
    sys.path.insert(0, str(ROOT))
    from examples import ubf  # noqa: E402
    row = lambda r: "(" + ", ".join(ubf.dec(x) for x in r) + ")"  # noqa: E731
    return ("例に使う 3 状態のマルコフ連鎖: ほどけ U・境界 B・折りたたみ F（この順に状態 1・2・3）。遷移行列（行が今の状態、列が次の状態）は "
            + ", ".join(row(r) for r in ubf.P) + "、定常分布は " + row(ubf.PI) + "、固有値は " + ", ".join(ubf.dec(x) for x in ubf.EIGENVALUES)
            + "。U と F の間には直接の遷移が無い。値は短い小数になるように選んである。計算は厳密に確かめ、読む人には小数で見せる。")


def ubf_loop_note() -> str:
    """詳細つり合いを満たさない比べる連鎖の値（examples/ubf.py の P_LOOP）。"""
    sys.path.insert(0, str(ROOT))
    from examples import ubf  # noqa: E402
    row = lambda r: "(" + ", ".join(ubf.dec(x) for x in r) + ")"  # noqa: E731
    re_, im = ubf.LOOP_EIGENVALUES[1]
    return ("比べるための連鎖（同じ 3 状態で、U と F の間も直接移れる）: 遷移行列は " + ", ".join(row(r) for r in ubf.P_LOOP)
            + "。定常分布は上と同じ " + row(ubf.PI) + " だが、詳細つり合いを満たさず、U → B → F → U の向きに確率流 " + ubf.dec(ubf.LOOP_CURRENT, 5)
            + " が回る。固有値は 1 と " + ubf.dec(re_) + " ± " + ubf.dec(im) + "i。")


def brief(name: str) -> dict:
    """依頼文。渡すのは目的・芯・完成像・約束・条件・見直しと、固定する線（置き場所・記号・数の根拠・図表の基準）だけ。
    説明の構成・形（文・図・触れるページ・動画）は、頼まれた側が決める（.claude/guides/rules.md）。"""
    plan = parse(plan_path(name))
    meta, sec = plan["meta"], plan["sections"]
    if meta.get("状態") not in ("承認", "材料"):
        raise Stop(f"{name} の状態は「{meta.get('状態')}」。利用者が構成案を確かめて「承認」にしてから learn-it に回す")
    missing = [h for h in REQUIRED if not sec.get(h)]
    if missing:
        raise Stop(f"{name} の構成案に欄が無い: {'・'.join(missing)}（docs/plans/_template.md の形にする）")
    unanswered = [h for h in TO_LEARN_IT if "〔" in sec.get(h, "")]
    if unanswered:
        raise Stop(f"{name} の構成案に、雛形の問い〔…〕が残っている: {'・'.join(unanswered)}（答えを書いて問いを消す）")
    lines = [LINE_PLACE.format(name=name, save_to=SAVE_TO), LINE_NOTATION.format(notation=NOTATION)] + LINES
    if re.search(r"U/B/F|ほどけ|折りたたみ|3 状態", sec["条件"]):
        lines.append("例の系の値: " + ubf_note())
        if "詳細つり合いを満たさない" in sec["条件"]:
            lines.append("例の系の値: " + ubf_loop_note())
    request = [f"/learn-it {plan['title']}", ""]
    for h in TO_LEARN_IT:
        if sec.get(h):
            note = [NOTES[h], ""] if h in NOTES else []
            request += [f"## {h}", "", *note, sec[h], ""]
    request += ["## 固定すること", "", "ここに書いたことだけは守ってください。ほか（構成・節の切り方・例の出し方・説明の形）は、目的と完成像に合わせて自由に決めてください。", ""]
    request += [f"- {l}" for l in lines]
    LESSONS.mkdir(parents=True, exist_ok=True)
    out = LESSONS / f"{name}.brief.md"
    out.write_text("\n".join(request).rstrip() + "\n", encoding="utf-8")
    return {"status": 0, "brief": str(out.relative_to(ROOT)), "chars": len("\n".join(request))}


def facts(name: str) -> str:
    """正しさと前提を確かめる読み手に渡す事実。構成案が無い・欄が無ければ空。"""
    p = PLANS / f"{name}.md"
    if not p.is_file():
        return ""
    sec = parse(p)["sections"]
    return "\n".join(f"## {h}\n\n{sec[h]}\n" for h in TO_CHECKER if sec.get(h))


def set_state(name: str, state: str, material: str | None) -> dict:
    if state not in STATES:
        raise Stop(f"状態は {'・'.join(STATES)} のどれか")
    p = plan_path(name)
    if state == "承認":
        check_prerequisites(name)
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
    found = sorted(q.stem for q in PLANS.glob("*.md") if not q.name.startswith("_"))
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
        elif args[:1] == ["facts"] and len(args) == 2:
            print(facts(args[1]))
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
