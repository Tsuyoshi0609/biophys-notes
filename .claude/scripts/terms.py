"""専門用語の辞書（progress/WORDING.json）と、本文で用語の意味を定義した所の印を読む（check.py・logic_build.py・reader.py が使う）。

印は [**確率ベクトル**]{.term}。_filters/logic.lua が「確率ベクトル（probability vector）」と出し、索引（terms/index.qmd）の行き先にする。
付けるのは、本文の文章で用語の意味を定義した所。初めて出る所でも、.claims の定義の中でもない（.claude/guides/page-format.md の「専門用語の印」）。
印の中の言葉が辞書の呼び名と字の上で違うとき（式が入るなど）は [**$k$ ステップの遷移確率**]{.term name="k ステップの遷移確率"} と書く。
Python 3.9 以上・標準ライブラリだけ。
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pages  # noqa: E402

WORDING = pages.ROOT / "progress" / "WORDING.json"
MARK_RE = re.compile(r'\[((?:\$[^$\n]*\$|[^\[\]\n])+)\]\{\.term(?:\s+name="([^"\n]+)")?\}')
NAMED_RE = re.compile(r"\*\*([^*。]+)\*\*(?:だ)?と(?:呼|言)")      # 呼び名を決めている文
KANA_ROWS = ("あいうえお", "かきくけこ", "さしすせそ", "たちつてと", "なにぬねの", "はひふへほ", "まみむめも", "やゆよ", "らりるれろ", "わゐゑをん")
VOWELS = ("あかさたなはまやらわ", "いきしちにひみりゐ", "うくすつぬふむゆる", "えけせてねへめれゑ", "おこそとのほもよろを")
SMALL = str.maketrans("ぁぃぅぇぉっゃゅょゎ", "あいうえおつやゆよわ")


def slug(en: str) -> str:
    return "term-" + re.sub(r"[^a-z0-9]+", "-", en.casefold()).strip("-")


def load() -> dict:
    """索引に載る用語（辞書のうち、よみ yomi のある語）。呼び名 → {ja, yomi, en, id}。"""
    if not WORDING.exists():
        return {}
    found = json.loads(WORDING.read_text(encoding="utf-8")).get("terms", [])
    return {t["ja"]: {"ja": t["ja"], "yomi": t["yomi"], "en": t.get("en", ""), "id": slug(t.get("en", ""))} for t in found if "yomi" in t}


def marks(text: str) -> list:
    """印の (呼び名, 行)。"""
    out = []
    for i, line in enumerate(text.split("\n"), 1):
        out += [(m.group(2) or m.group(1).replace("*", ""), i) for m in MARK_RE.finditer(line)]
    return out


def expand(text: str) -> str:
    """印を、ページに見える形（用語（English））に戻す。"""
    known = load()

    def shown(m):
        t = known.get(m.group(2) or m.group(1).replace("*", ""))
        return m.group(1) + (f"（{t['en']}）" if t else "")
    return MARK_RE.sub(shown, text)


def unmarked(lines: list) -> list:
    """呼び名を決めているのに、印の無い言葉（行, 言葉）。分野の用語か、そのページだけの呼び名かは、書く側が見る。"""
    done = {w for s in lines for w in re.findall(r"\*\*([^*]+)\*\*（[A-Za-z]", s)}
    return [(i, w) for i, s in enumerate(lines, 1) for w in NAMED_RE.findall(s) if w not in done]


def kana_key(yomi: str) -> str:
    """五十音順に並べるための字。濁点・半濁点を外し、小さい字を大きくし、長音をその母音にする。"""
    out = ""
    for c in unicodedata.normalize("NFD", yomi):
        if unicodedata.combining(c):
            continue
        c = c.translate(SMALL)
        if c == "ー" and out:
            c = next((v[0] for v in VOWELS if out[-1] in v), c)
        out += c
    return out


def en_key(en: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", en.casefold()).split())


def index(listed: list) -> dict:
    """索引。names は呼び名 → 英語と行き先の id（フィルタが印を書き換える）、ja・en は見出しの文字ごとの用語の並び。"""
    known, places = load(), {}
    for page in listed:
        for name, _ in marks(pages.flow((pages.ROOT / page).read_text(encoding="utf-8"))):
            if name in known and page not in places.setdefault(name, []):
                places[name].append(page)
    found = [{**known[n], "pages": p} for n, p in places.items()]

    def grouped(items, head):
        out = []
        for t in items:
            if not out or out[-1]["head"] != head(t):
                out.append({"head": head(t), "terms": []})
            out[-1]["terms"].append(t)
        return out
    ja = sorted(found, key=lambda t: (kana_key(t["yomi"]), t["yomi"]))
    en = sorted(found, key=lambda t: en_key(t["en"]))
    return {"names": known,
            "ja": grouped(ja, lambda t: next((r[0] + "行" for r in KANA_ROWS if kana_key(t["yomi"])[0] in r), "ほか")),
            "en": grouped(en, lambda t: en_key(t["en"])[0].upper())}


def problems(texts: dict, nodes: list) -> list:
    """(場所, 何が問題か)。texts は公開のページ → 本文、nodes は主張の一覧（名前とページ）。"""
    known, out, ids, defined = load(), [], {}, {}
    for t in known.values():
        where = "progress/WORDING.json"
        if not re.fullmatch(r"[ぁ-んー]+", t["yomi"]):
            out.append((where, f"「{t['ja']}」の yomi は、ひらがなで書く（五十音順に並べる）"))
        if not t["en"]:
            out.append((where, f"「{t['ja']}」の en が無い（索引に載る用語には英語が要る）"))
        elif t["id"] in ids:
            out.append((where, f"「{t['ja']}」と「{ids[t['id']]}」の en が同じ（索引の行き先が重なる）"))
        ids[t["id"]] = t["ja"]
    flows = {p: pages.flow(text) for p, text in texts.items()}
    for p, text in texts.items():
        seen = marks(flows[p])
        for name, i in marks(pages.masked(pages.strip_front_matter(text))[0]):
            if (name, i) not in seen:
                out.append((f"{p}:{i}", f"用語「{name}」の印が、見出しか畳みの中にある。本文の文章で意味を定義した所に付ける"))
        for k, (name, i) in enumerate(seen):
            if name not in known:
                out.append((f"{p}:{i}", f"用語「{name}」が辞書に無い。progress/WORDING.json に ja・yomi・en を足す"))
            elif name in [n for n, _ in seen[:k]]:
                out.append((f"{p}:{i}", f"用語「{name}」の印が 2 つある。意味を定義した所の 1 つだけに付ける"))
            else:
                defined.setdefault(name, set()).add(p)
    for n in nodes:
        if n["name"] in known and n["page"] in texts and n["page"] not in defined.get(n["name"], set()):
            out.append((n["page"], f"「{n['name']}」を主張に置いているのに、本文の文章で意味を定義した所に用語の印が無い"))
    lost = sorted((t for t in known if t not in defined), key=len, reverse=True)
    for p, text in flows.items():
        rest = re.sub(r"\$\$.*?\$\$|\$[^$\n]*\$|\]\([^)\n]*\)|\{[^}\n]*\}", " ", MARK_RE.sub(" ", text), flags=re.S)
        for name in sorted(known, key=len, reverse=True):      # 長い用語の一部になっている短い用語を数えない
            if name in rest and name in lost:
                out.append((p, f"用語「{name}」を使っているのに、どのページの本文にも、意味を定義した所（用語の印）が無い"))
            rest = rest.replace(name, " ")
    return out
