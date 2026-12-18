---
name: lesson
description: learn-it で作った説明（_lessons/ の題のフォルダ）を教材サイトの下書きのページに取り込むとき（/lesson import）、下書きを直すとき（/lesson edit）、見直したページを公開するとき（/lesson publish）に使う。
---
# lesson

## 目的

learn-it の出力（`core.md`・触れるページ・動画）を、このサイトの 1 ページにして、直して、公開する。
良い結果: ページが雛形（`.claude/rules/page.md`）の 6 つの節を持ち、文字が表のマクロで書かれ、`check.py` が 0 件で、読む人が前後のページとつないで読める。
悪い結果: learn-it の材料の見出し（要点・絵・誤解）が残ったまま／表と違う文字／見直していないページが公開される。
迷ったら: 公開しない（下書きのまま聞く）。

## 使い方

| 依頼 | 段 |
|---|---|
| `/lesson import [<題のフォルダ>] [<部>]` | 取り込み → 書き直し → 見せる |
| `/lesson edit <ページ> <直したいこと>`、または取り込んだページへの直しの依頼 | 直す → 見せる |
| `/lesson publish <ページ>` | 公開する（この依頼が push の依頼を兼ねる） |

## 手順

### import

1. 【判断】題のフォルダを決める。引数が無ければ `_lessons/` の中で `core.md` を持ち、まだ取り込んでいない（同じ名前のページが無い）ものを並べ、
   1 つならそれ、2 つ以上なら聞く。部（`statmech`・`quantum`・`math`・`advanced`）と置く位置（`--after`）は、題と今の目次から決めて、
   報告の 1 行目に書く（違えば利用者が言う）
2. 【機械】`.venv/bin/python .claude/scripts/import_lesson.py <題のフォルダ> --part <部> [--after <ページ名>]` → 最後の行の JSON。
   `status: 1` なら `error` を示して止まる
3. 【判断】書いたページの `<!-- TODO` を全部埋め、本文を `.claude/rules/writing.md` の文体に書き直す。
   - 材料の見出し（要点・絵・例・誤解）は消し、話の順の見出しにする。誤解は本文の該当する所で正す
   - 式の文字は表のマクロで（`.claude/rules/notation.md`）。表に無い量が要るなら、先に `notation/notation.toml` に足して `notation_build.py` を打つ
   - 通しの例（二重井戸）の節を書く。数を出すなら Python のセルで計算する
   - 前提・研究ではどこに出るかのリンクは、いまある・予定のページから選ぶ。無いページへのリンクは書かない
4. 【機械】`./scripts/render.sh` → `.venv/bin/python .claude/scripts/check.py`。問題があれば 3 に戻る（2 回まで。残れば示す）
5. 【機械】プレビューを出す: `./scripts/render.sh preview --no-browser --port 4321` を裏で動かし、`http://localhost:4321/<部>/<名前>.html` を返す
6. 【機械】コミットする（push しない）。報告: 何を書いたか 2〜3 行・プレビューの URL・残した判断（部と位置）

### edit

1. 【判断】依頼どおりに直す。直す範囲は依頼の範囲だけ。決まり（rules）と食い違う依頼なら、食い違いを示してどちらにするか聞く
2. 【機械】import の 4〜6 と同じ（プレビューが動いていれば URL だけ返す）

### publish

1. 【機械】`.venv/bin/python .claude/scripts/publish_page.py <部>/<名前>.qmd`。`status: 1`（TODO が残る）なら示して止まる
2. 【機械】`./scripts/render.sh` → `check.py` が 0 件 → コミット → `git push origin main`
3. 【機械】`gh run watch` で Actions の終わりを待ち、公開の URL（`https://tsuyoshi0609.github.io/biophys-notes/<部>/<名前>.html`）が 200 を返すかを確かめて報告する

## 規則

- push するのは publish の段だけ。import・edit では push しない（`.claude/rules/publish.md`）
- 未発表の研究・他人の情報を、下書きでも書かない。`_lessons/` の題が未発表の研究を含むなら、取り込まずに止まって聞く
- `_lessons/` の中は直さない（材料として読むだけ）
- 動画が 20 MB を超えて縮められなければ止まる（`.claude/rules/media.md`）
