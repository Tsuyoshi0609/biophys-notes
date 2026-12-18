"""learn-it の題のフォルダを、下書きのページにする。

    .venv/bin/python .claude/scripts/import_lesson.py <題のフォルダ> --part statmech [--slug <名前>] [--after <ページ名>]

すること（決まりは .claude/rules/page.md・media.md）:
  - core.md の 6 つの節を、ページの雛形（.claude/rules/page.md・structure.md）に流し込んで <部>/<名前>.qmd を書く（draft: true）。
    --plan（構成案）があれば、その節を目標・結果・確かめの問いつきで本文に並べる
    書き直しの要る所には <!-- TODO: … --> を残す（残ったままでは公開できない。check.py の todo）
  - 触れるページ（index.html）と、そこから読む手元のファイルを <部>/media/<名前>/ に写して iframe で埋める
  - 動画（<名前>.mp4・.srt・.png）を <部>/media/ に写す。字幕は .vtt に直す。20 MB を超えたら ffmpeg で縮める
  - _quarto.yml の book.chapters の、その部の中（--after のページの次、無ければ末尾）に足す
既にページがあれば何も書かずに止まる。標準出力の最後の行は JSON（page・media・todo）。
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE = ["1 文の答え", "要点", "絵", "例", "誤解", "確かめの問い"]
VIDEO_MAX = 20 * 2**20
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class Stop(Exception):
    pass


def sections(text: str) -> tuple[str, dict]:
    title, out, cur = "", {}, None
    for line in text.splitlines():
        if not title and line.startswith("# "):
            title = line[2:].strip()
            continue
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1)
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return title, {k: "\n".join(v).strip() for k, v in out.items()}


def questions(body: str) -> list[tuple[str, str]]:
    """「1. 問い」と、その下の「答え: …」の組。"""
    out = []
    for block in re.split(r"(?m)^(?=\s*\d+[.)]\s)", body):
        block = block.strip()
        if not block:
            continue
        q, a = re.split(r"答え[:：]", block, maxsplit=1) if re.search(r"答え[:：]", block) else (block, "")
        q = re.sub(r"^\d+[.)]\s*", "", q.strip())
        out.append((q.strip(), a.strip()))
    return out


def srt_to_vtt(srt: str) -> str:
    body = re.sub(r"(\d\d:\d\d:\d\d),(\d\d\d)", r"\1.\2", srt.replace("\r\n", "\n"))
    return "WEBVTT\n\n" + body.strip() + "\n"


def copy_page(src_dir: Path, dest: Path) -> list[str]:
    """index.html と、そこから相対パスで読む手元のファイルを写す。"""
    html = (src_dir / "index.html").read_text(encoding="utf-8")
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_dir / "index.html", dest / "index.html")
    copied = ["index.html"]
    for ref in sorted(set(re.findall(r"""(?:src|href)\s*=\s*["']([^"'#?]+)["']""", html))):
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
    head = next((i for i, l in enumerate(lines) if l.strip() == f"- part: {part}/index.qmd"), None)
    if head is None:
        raise Stop(f"_quarto.yml の book.chapters に - part: {part}/index.qmd が無い（先に部を作る）")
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


def plan_sections(text: str) -> list[dict]:
    """構成案の「節」の欄: ### 題 と「- 目標: …」「- 結果: …」「- 主張: …」「- 読む人の問い: …」「- 柱の式: …」「- 境目: …」「- 確かめの問い: … → …」。"""
    out = []
    for line in text.splitlines():
        if line.startswith("### "):
            out.append({"title": line[4:].strip()})
        elif out:
            m = re.match(r"^-\s*(目標|結果|主張|読む人の問い|柱の式|境目|確かめの問い)[:：]\s*(.*)$", line)
            if m:
                out[-1][m.group(1)] = m.group(2).strip()
    return out


def check_block(q: str, a: str) -> list[str]:
    return [":::: {.check}", q, "", '::: {.callout-tip collapse="true"}', "## 答え", "", a or "<!-- TODO: 答え -->", ":::", "::::", ""]


def build_page(title: str, sec: dict, slug: str, has_page: bool, video: dict | None, plan: dict | None = None) -> str:
    """雛形（.claude/rules/page.md・structure.md）。構成案があれば、その節を目標・結果・確かめの問いつきで並べる。"""
    ps = plan["sections"] if plan else {}
    out = ["---", f'title: "{title}"', "draft: true", "---", "",
           "## 導入", "", "<!-- TODO: 問い・立ち位置・結論の予告を 3〜6 文で（構成案の問い・立ち位置・結論から。.claude/rules/structure.md） -->", ""]
    for h in ("問い", "立ち位置", "結論"):
        if ps.get(h):
            out += [f"<!-- 構成案の{h}: {ps[h]} -->", ""]
    out += ["## 前提", "", "::: {.prereq}", ":::", "",
            "## このページの文字", "", "<!-- TODO: 新しく使う文字を、文字の表の名前で並べる -->", "",
            "## 本文", ""]
    if ps.get("例"):
        out += [f"<!-- 構成案の例: {ps['例']}。例は使う所で、初めて会う読む人に紹介する。例を共有していることは本文に書かない"
                "（.claude/rules/readability.md の 3） -->", ""]
    for s in plan_sections(ps.get("節", "")):
        q, _, a = s.get("確かめの問い", "").partition("→")
        out += [f"### {s['title']}", "", "::: {.goal}", s.get("目標", "<!-- TODO: 節の目標 -->"), ":::", "",
                f"<!-- TODO: 主張を定義・定理と証明で書く（.claude/rules/math.md）。構成案の主張: {s.get('主張', '')} -->", "",
                "<!-- TODO: ブロックの間を文で: 読む人の問い・柱の式の読み方と意味と使い道・境目・つながり（.claude/rules/readability.md）。"
                + "".join(f"構成案の{k}: {s[k]}。" for k in ("読む人の問い", "柱の式", "境目") if s.get(k)) + " -->", "",
                "::: {.result}", s.get("結果", "<!-- TODO: 節の結果 -->"), ":::", ""]
        out += check_block(q.strip() or "<!-- TODO: 確かめの問い -->", a.strip())
    out += ["<!-- TODO: 下の learn-it の材料を本文の節に書き直して移し、この材料の節は消す（.claude/rules/writing.md） -->", "",
            sec.get("1 文の答え", ""), ""]
    for h in ("要点", "絵", "例", "誤解"):
        if sec.get(h):
            out += [f"### 材料: {h}", "", sec[h], ""]
    if video:
        track = f'\n  <track kind="subtitles" src="{video["vtt"]}" srclang="ja" label="日本語" default>' if video.get("vtt") else ""
        poster = f' poster="{video["png"]}"' if video.get("png") else ""
        out += ["```{=html}", f'<video controls preload="metadata"{poster} style="width:100%">',
                f'  <source src="{video["mp4"]}" type="video/mp4">{track}', "</video>", "```", ""]
    if has_page:
        out += ["```{=html}", f'<iframe src="media/{slug}/index.html" loading="lazy" title="{title}"',
                '        style="width:100%; height:80vh; border:1px solid #ddd; border-radius:6px"></iframe>', "```", "",
                f"[別の窓で開く](media/{slug}/index.html)", ""]
    out += ["## 関連する話題", ""]
    out += [ps["関連する話題"], ""] if ps.get("関連する話題") else ["<!-- TODO: 関連する話題 2〜4 個 -->", ""]
    out += ["## まとめ", "", "<!-- TODO: 導入の問いへの答えを、主張を参照して 3〜6 文で -->", ""]
    out += ["## 演習", ""]
    qs = questions(sec.get("確かめの問い", ""))
    for i, (q, a) in enumerate(qs, 1):
        out += [f"{i}. {q}", "", '::: {.callout-tip collapse="true"}', "## 答え", "", a or "<!-- TODO: 答え -->", ":::", ""]
    if not qs:
        out += ["<!-- TODO: 演習 2〜4 問（答えは折りたたむ） -->", ""]
    out += ["## このページを使うページ", "", "::: {.used-in}", ":::", ""]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--part", required=True, help="部のフォルダ名（statmech など）")
    ap.add_argument("--slug", help="ページ名。無ければフォルダ名から日付を除いたもの")
    ap.add_argument("--after", help="この名前のページの次に置く（無ければ部の末尾）")
    ap.add_argument("--plan", help="構成案（_plans/<名前>.md）。あれば、その節を目標・結果・確かめの問いつきで雛形に並べる")
    a = ap.parse_args()
    try:
        src = Path(a.folder).expanduser().resolve()
        core = src / "core.md"
        if not core.is_file():
            raise Stop(f"{core} が無い（learn-it の題のフォルダを渡す）")
        slug = a.slug or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", src.name)
        if not SLUG_RE.match(slug):
            raise Stop(f"ページ名 {slug!r} は英小文字・数字・ハイフンにする（--slug）")
        part_dir = ROOT / a.part
        if not (part_dir / "index.qmd").is_file():
            raise Stop(f"{a.part}/index.qmd が無い（先に部を作る）")
        page = part_dir / f"{slug}.qmd"
        if page.exists():
            raise Stop(f"{page.relative_to(ROOT)} が既にある（別の --slug にするか、手で直す）")
        title, sec = sections(core.read_text(encoding="utf-8"))
        missing = [h for h in CORE if h not in sec]
        if missing:
            raise Stop(f"core.md に節が無い: {', '.join(missing)}")

        media, video = [], None
        has_page = (src / "index.html").is_file()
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
        text = build_page(title or slug, sec, slug, has_page, video, plan)
        add_to_book(a.part, f"{a.part}/{slug}.qmd", a.after)
        page.write_text(text, encoding="utf-8")
    except Stop as e:
        print(json.dumps({"status": 1, "error": str(e)}, ensure_ascii=False))
        return 1
    print(json.dumps({"status": 0, "page": str(page.relative_to(ROOT)), "media": media,
                      "todo": text.count("<!-- TODO")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
