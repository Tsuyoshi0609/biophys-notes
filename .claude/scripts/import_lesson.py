"""learn-it の題のフォルダを、下書きのページの出発点にする。

    .venv/bin/python .claude/scripts/import_lesson.py <題のフォルダ> --part statmech [--slug <名前>] [--after <ページ名>] [--plan <構成案>]

すること（決まりは .claude/guides/page-format.md・page-writing.md・page-figures.md）:
  - learn-it の説明を、筋と順を崩さずに <部>/<名前>.qmd（draft: true）の本文にする。雛形の節に振り分けない。
    触れるページ（index.html）があれば、その本文（<main>）を pandoc で markdown にする。無ければ core.md をそのまま置く
      見出しの順・段落・式（$…$・$$…$$）・表・画像はそのまま残す
      操作の部品（ボタン・入力のある、id の付いた塊）は、触れるページを埋める iframe にし、data-anchor でその部品を指す。
      部品ごとに、page-figures.md の「触れる部品」の判断基準で見る <!-- TODO --> を添える
      （src に #部品 を付けると、ブラウザが読む人のページごとその位置へ動かす。_theme/frames.html が iframe の中だけを動かす）
      スクリプトが式を描く所（data-tex）は式にし、スクリプトが入れる数（[[名前]]）は印と <!-- TODO --> にする（数はセルで計算して入れる）
      スクリプトが中身を入れる所（行の無い表・中身の空な id の付いた要素）は <!-- TODO --> にする
      図（svg・canvas）は、何の図かを書いた <!-- TODO --> にする（セルで描き直すか、部品として埋めるか、消すかは書き手が決める）
  - 頭に <!-- TODO --> を 1 つ置く。直し終えて消すまで公開できない（check.py の todo・publish_page.py）。
    --plan（構成案）があれば、題と、目的・芯・完成像・約束・条件を、書き手のためのコメントとして添える
  - 触れるページと、そこから読む手元のファイルを <部>/media/<名前>/ に写す
  - 動画（<名前>.mp4・.srt・.png）を <部>/media/ に写す。字幕は .vtt に直す。20 MB を超えたら ffmpeg で縮める
  - _quarto.yml の book.chapters の、その部の中（--after のページの次、無ければ末尾）に足す（既にあれば足さない）。
    部にページがまだ無く - <部>/index.qmd と書いてあれば、- part: <部>/index.qmd に直してから足す
既にページがあれば何も書かずに止まる。標準出力の最後の行は JSON（page・media・todo・figures・widgets）。
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VIDEO_MAX = 20 * 2**20
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
DROP = {"script", "style", "template", "noscript", "head"}
CONTROLS = {"input", "button", "select", "textarea"}
PICTURES = {"svg", "canvas"}
TOKEN = "ZZQ{}{}ZZ"            # pandoc が手を付けない目印（英字と数字だけ）
SLOT_RE = re.compile(r"\[\[([^\]]+)\]\]")   # 触れるページのスクリプトが数を入れる所


class Stop(Exception):
    pass


# ---- 触れるページの本文を木にする（標準ライブラリの html.parser だけ） ----

class Node:
    def __init__(self, tag: str, attrs: dict, parent: "Node | None"):
        self.tag, self.attrs, self.parent, self.children = tag, attrs, parent, []

    def walk(self):
        for c in self.children:
            if isinstance(c, Node):
                yield c
                yield from c.walk()

    def find(self, tag: str) -> "Node | None":
        return next((n for n in self.walk() if n.tag == tag), None)

    def text(self) -> str:
        return "".join(c if isinstance(c, str) else c.text() for c in self.children)


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, {k: (v or "") for k, v in attrs}, self.cur)
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, {k: (v or "") for k, v in attrs}, self.cur))

    def handle_endtag(self, tag):
        k = self.cur
        while k is not self.root and k.tag != tag:
            k = k.parent
        if k is not self.root:
            self.cur = k.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def serialize(n) -> str:
    if isinstance(n, str):
        return html.escape(n, quote=False)
    if n.tag == "#root":
        return "".join(serialize(c) for c in n.children)
    attrs = "".join(f' {k}="{html.escape(v)}"' for k, v in n.attrs.items())
    if n.tag in VOID:
        return f"<{n.tag}{attrs}>"
    return f"<{n.tag}{attrs}>" + "".join(serialize(c) for c in n.children) + f"</{n.tag}>"


def has(n: Node, tags: set) -> bool:
    return any(m.tag in tags for m in n.walk())


def title_of_widget(n: Node) -> str:
    h = next((m for m in n.walk() if m.tag in ("h2", "h3", "h4", "summary", "legend")), None)
    return re.sub(r"\s+", " ", h.text()).strip() if h else n.attrs.get("aria-label", "")


class Converter:
    """触れるページの本文を markdown にする。式・図・部品は目印に置き換え、pandoc の後で戻す。"""

    def __init__(self, slug: str):
        self.slug, self.math, self.figures, self.widgets, self.slots = slug, [], [], [], []

    def mark(self, kind: str, value) -> str:
        if kind == "T":                            # TODO の文（式の目印と同じ所に預け、pandoc の後で戻す）
            self.math.append(("T", value))
            return TOKEN.format("M", len(self.math) - 1)
        store = {"M": self.math, "F": self.figures, "W": self.widgets}[kind]
        store.append(value)
        return TOKEN.format(kind, len(store) - 1)

    def protect_math(self, text: str) -> str:
        text = re.sub(r"\$\$(.+?)\$\$", lambda m: self.mark("M", ("$$", m.group(1).strip())), text, flags=re.S)
        return re.sub(r"(?<!\\)\$(?!\s)([^$\n]+?)(?<!\s)\$", lambda m: self.mark("M", ("$", m.group(1))), text)

    def transform(self, n: Node) -> None:
        out = []
        for c in n.children:
            if isinstance(c, str):
                out.append(c if n.tag in ("pre", "code") else self.protect_math(c))
                continue
            if c.tag in DROP:
                continue
            if c.tag == "h1":                      # 題は頭（title:）に入る
                continue
            if c.tag == "figure" and has(c, PICTURES) or c.tag in PICTURES:
                cap = c.find("figcaption") or c.find("title")
                caption = re.sub(r"\s+", " ", cap.text()).strip() if cap else ""
                out.append(Node("p", {}, n))
                out[-1].children.append(self.mark("F", (c.attrs.get("id", ""), caption)))
                continue
            if c.attrs.get("id") and has(c, CONTROLS) and not has(c, {"h2"}):
                out.append(Node("p", {}, n))
                out[-1].children.append(self.mark("W", (c.attrs["id"], title_of_widget(c))))
                continue
            if "data-tex" in c.attrs:              # スクリプトが描く式。スクリプトが入れる数は印にする
                tex = c.attrs["data-tex"]
                names = SLOT_RE.findall(tex)
                self.slots += names
                tex = SLOT_RE.sub(lambda m: r"\boxed{\mathtt{" + m.group(1).replace("_", r"\_") + "}}", tex)
                display = c.tag == "div" or "display" in c.attrs.get("class", "")
                out.append(self.mark("M", ("$$" if display else "$", tex)))
                if names:
                    out.append(self.mark("T", f"数 {'・'.join(dict.fromkeys(names))} を、セルで計算して入れる"))
                continue
            if c.tag == "table" and not any(m.tag == "tr" and m.parent.tag != "thead" for m in c.walk()):
                self.transform(c)
                out += [c, Node("p", {}, n)]
                out[-1].children.append(self.mark("T", f"表{' #' + c.attrs['id'] if c.attrs.get('id') else ''} の行は、触れるページのスクリプトが入れていた。セルで計算して作る"))
                continue
            if (c.attrs.get("id") and c.tag not in VOID and not c.text().strip()
                    and not has(c, VOID | PICTURES | {"iframe", "video"})):
                out.append(self.mark("T", f"#{c.attrs['id']} の中身は、触れるページのスクリプトが入れていた。要るならセルで作り、要らなければ消す"))
                continue
            if c.tag in ("img", "source", "video") and c.attrs.get("src") and not re.match(r"^[a-z]+:|^/", c.attrs["src"]):
                c.attrs["src"] = f"media/{self.slug}/{c.attrs['src']}"
            self.transform(c)
            out.append(c)
        n.children = out

    def restore(self, md: str) -> str:
        def back(m):
            kind, i = m.group(1), int(m.group(2))
            if kind == "M":
                fence, tex = self.math[i]
                if fence == "T":
                    return f"<!-- TODO: {tex} -->"
                return f"$${tex}$$" if fence == "$$" else f"${tex}$"
            if kind == "F":
                fid, caption = self.figures[i]
                where = f"media/{self.slug}/index.html" + (f"#{fid}" if fid else "")
                return (f"<!-- TODO: 材料の図「{caption or fid or '名前なし'}」（{where}）。図はその説明の足場になる位置に置く。"
                        "セルで描き直すか、触れるページの部品として埋めるか、要らなければ消す（.claude/guides/page-figures.md） -->")
            wid, title = self.widgets[i]
            return (f"<!-- TODO: 材料の部品「{title}」。.claude/guides/page-figures.md の「触れる部品」の判断基準（読む人が何を動かして何に気づくか・"
                    "数を打たせず量の絵を動かす・結果を絵で見せる・状態を記号と短い言葉で）で見る。満たせば下の埋め込みを使い、"
                    "満たさなければ _theme/widgets.html の道具で作り直す -->\n\n"
                    "```{=html}\n" f'<iframe src="media/{self.slug}/index.html" data-anchor="{wid}" loading="lazy" title="{html.escape(title)}"\n'
                    '        class="lesson-frame"></iframe>\n```')
        md = re.sub(r"ZZQ([MFW])(\d+)ZZ", back, md)
        # 表示の式は、前後を空けた段落にする
        md = re.sub(r"[ \t]*\$\$(.+?)\$\$[ \t]*", lambda m: "\n\n$$\n" + m.group(1).strip() + "\n$$\n\n", md, flags=re.S)
        return re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"


def pandoc() -> list:
    if shutil.which("pandoc"):
        return ["pandoc"]
    if shutil.which("quarto"):
        return ["quarto", "pandoc"]
    raise Stop("pandoc が無い（Quarto に入っている。quarto を PATH に入れる）")


def html_to_markdown(page_html: str, slug: str) -> tuple[str, str, Converter]:
    t = Tree()
    t.feed(page_html)
    h1 = t.root.find("h1")
    title = re.sub(r"\s+", " ", h1.text()).strip() if h1 else ""
    if not title and t.root.find("title"):
        title = t.root.find("title").text().strip()
    body = t.root.find("main") or t.root.find("body") or t.root
    conv = Converter(slug)
    conv.transform(body)
    fmt = ("markdown-raw_html-native_divs-native_spans-fenced_divs-bracketed_spans-header_attributes"
           "-link_attributes-simple_tables-multiline_tables-smart")
    r = subprocess.run(pandoc() + ["-f", "html", "-t", fmt, "--wrap=none"], input="".join(serialize(c) for c in body.children),
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise Stop(f"pandoc が止まった: {r.stderr.strip()[:300]}")
    return title, conv.restore(r.stdout), conv


def core_to_markdown(text: str) -> tuple[str, str]:
    """core.md をそのまま本文にする（触れるページが無いとき）。# の題は頭に入れ、節の見出しは ## のまま。"""
    m = re.search(r"^#\s+(.+?)\s*$", text, re.M)
    title = m.group(1) if m else ""
    body = re.sub(r"^#\s+.+\n", "", text, count=1, flags=re.M) if m else text
    return title, body.strip() + "\n"


def srt_to_vtt(srt: str) -> str:
    body = re.sub(r"(\d\d:\d\d:\d\d),(\d\d\d)", r"\1.\2", srt.replace("\r\n", "\n"))
    return "WEBVTT\n\n" + body.strip() + "\n"


def copy_page(src_dir: Path, dest: Path) -> list[str]:
    """index.html と、そこから相対パスで読む手元のファイルを写す。"""
    page_html = (src_dir / "index.html").read_text(encoding="utf-8")
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_dir / "index.html", dest / "index.html")
    copied = ["index.html"]
    for ref in sorted(set(re.findall(r"""(?:src|href)\s*=\s*["']([^"'#?]+)["']""", page_html))):
        if re.match(r"^[a-z]+:|^/|^data:", ref) or ".." in Path(ref).parts:
            continue
        f = src_dir / ref
        if f.is_file():
            (dest / ref).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest / ref)
            copied.append(ref)
    return copied


def copy_video(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.stat().st_size <= VIDEO_MAX:
        shutil.copy2(src, dest)
        return
    if not shutil.which("ffmpeg"):
        raise Stop(f"{src.name} は {src.stat().st_size / 2**20:.1f} MB で 20 MB を超えるが、ffmpeg が無く縮められない")
    for crf in (28, 32, 36):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-c:v", "libx264", "-crf", str(crf),
                        "-preset", "slow", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(dest)], check=True)
        if dest.stat().st_size <= VIDEO_MAX:
            return
    raise Stop(f"{src.name} を crf 36 まで縮めても 20 MB を超える（{dest.stat().st_size / 2**20:.1f} MB）。動画を分ける")


def add_to_book(part: str, page: str, after: str | None) -> None:
    p = ROOT / "_quarto.yml"
    lines = p.read_text(encoding="utf-8").split("\n")
    if any(l.strip() == f"- {page}" for l in lines):
        return
    head = next((i for i, l in enumerate(lines) if l.strip() == f"- part: {part}/index.qmd"), None)
    if head is None:
        # ページの無い部は - <部>/index.qmd と書いてある（.claude/guides/page-format.md）。最初のページを足すときに部の形に直す
        head = next((i for i, l in enumerate(lines) if l.strip() == f"- {part}/index.qmd"), None)
        if head is None:
            raise Stop(f"_quarto.yml の book.chapters に {part}/index.qmd が無い（先に部を作る）")
        lines[head] = lines[head].replace(f"- {part}/index.qmd", f"- part: {part}/index.qmd")
    indent = len(lines[head]) - len(lines[head].lstrip())
    end = head + 1
    while end < len(lines) and lines[end].strip() and len(lines[end]) - len(lines[end].lstrip()) > indent:
        end += 1
    block = lines[head + 1:end]
    item = " " * (indent + 4) + f"- {page}"
    if not any(l.strip() == "chapters:" for l in block):
        lines[end:end] = [" " * (indent + 2) + "chapters:", item]
    else:
        pos = end
        if after:
            hit = [i for i in range(head + 1, end) if lines[i].strip() == f"- {part}/{after}.qmd"]
            if not hit:
                raise Stop(f"--after {after}: {part}/{after}.qmd が {part} の chapters に無い")
            pos = hit[0] + 1
        lines.insert(pos, item)
    p.write_text("\n".join(lines), encoding="utf-8")


def build_page(title: str, body: str, video: dict | None, plan: dict | None, source: str) -> str:
    ps = plan["sections"] if plan else {}
    out = ["---", f'title: "{title}"', "draft: true", "---", "",
           f"<!-- TODO: 下は learn-it の説明（{source}）をそのまま写したもの。筋と順を保ったまま、このサイトのページに直す。"
           "直し方の判断基準は .claude/guides/page-writing.md、動かせない線は .claude/guides/page-format.md。"
           "後で参照する定義・定理は節の終わりの :::: {.claims} に、数はセルに。直し終えたら、このコメントと下の構成案のコメントを消す -->", ""]
    for h in ("目的", "芯", "完成像", "約束", "条件"):
        if ps.get(h):
            out += [f"<!-- 構成案の{h}: {ps[h]} -->", ""]
    if video:
        track = f'\n  <track kind="subtitles" src="{video["vtt"]}" srclang="ja" label="日本語" default>' if video.get("vtt") else ""
        poster = f' poster="{video["png"]}"' if video.get("png") else ""
        out += ["<!-- TODO: 説明の動画。足場になる位置に移すか、要らなければ消す -->", "",
                "```{=html}", f'<video controls preload="metadata"{poster} style="width:100%">',
                f'  <source src="{video["mp4"]}" type="video/mp4">{track}', "</video>", "```", ""]
    out.append(body)
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--part", required=True, help="部のフォルダ名（statmech など）")
    ap.add_argument("--slug", help="ページ名。無ければフォルダ名から日付を除いたもの")
    ap.add_argument("--after", help="この名前のページの次に置く（無ければ部の末尾）")
    ap.add_argument("--plan", help="構成案（docs/plans/<名前>.md）。あれば、題と、目的・芯・完成像・約束・条件をコメントとして添える")
    a = ap.parse_args()
    try:
        src = Path(a.folder).expanduser().resolve()
        has_page, core = (src / "index.html").is_file(), src / "core.md"
        if not has_page and not core.is_file():
            raise Stop(f"{src} に index.html も core.md も無い（learn-it の題のフォルダを渡す）")
        slug = a.slug or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", src.name)
        if not SLUG_RE.match(slug):
            raise Stop(f"ページ名 {slug!r} は英小文字・数字・ハイフンにする（--slug）")
        part_dir = ROOT / a.part
        if not (part_dir / "index.qmd").is_file():
            raise Stop(f"{a.part}/index.qmd が無い（先に部を作る）")
        page = part_dir / f"{slug}.qmd"
        if page.exists():
            raise Stop(f"{page.relative_to(ROOT)} が既にある（別の --slug にするか、手で直す）")

        figures, widgets, slots = [], [], []
        if has_page:
            title, body, conv = html_to_markdown((src / "index.html").read_text(encoding="utf-8"), slug)
            figures, widgets, slots = conv.figures, conv.widgets, conv.slots
            source = "触れるページ index.html の本文"
        else:
            title, body = core_to_markdown(core.read_text(encoding="utf-8"))
            source = "core.md"

        media, video = [], None
        if has_page:
            media += [f"{a.part}/media/{slug}/{f}" for f in copy_page(src, part_dir / "media" / slug)]
        mp4 = src / f"{slug}.mp4"
        if not mp4.is_file():
            mp4s = sorted(src.glob("*.mp4"))
            mp4 = mp4s[0] if len(mp4s) == 1 else None
        if mp4:
            video = {"mp4": f"media/{slug}.mp4"}
            copy_video(mp4, part_dir / "media" / f"{slug}.mp4")
            srt, png = mp4.with_suffix(".srt"), mp4.with_suffix(".png")
            if srt.is_file():
                (part_dir / "media" / f"{slug}.vtt").write_text(srt_to_vtt(srt.read_text(encoding="utf-8")), encoding="utf-8")
                video["vtt"] = f"media/{slug}.vtt"
            if png.is_file():
                shutil.copy2(png, part_dir / "media" / f"{slug}.png")
                video["png"] = f"media/{slug}.png"
            media += [f"{a.part}/{v}" for v in video.values()]

        plan = None
        if a.plan:
            import plans
            plan = plans.parse(Path(a.plan).expanduser().resolve())
            title = plan["title"] or title
        text = build_page(title or slug, body, video, plan, source)
        add_to_book(a.part, f"{a.part}/{slug}.qmd", a.after)
        page.write_text(text, encoding="utf-8")
    except Stop as e:
        print(json.dumps({"status": 1, "error": str(e)}, ensure_ascii=False))
        return 1
    print(json.dumps({"status": 0, "page": str(page.relative_to(ROOT)), "media": media,
                      "todo": text.count("<!-- TODO"), "figures": len(figures), "widgets": [w[0] for w in widgets],
                      "numbers": len(slots)},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
