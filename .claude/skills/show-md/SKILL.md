---
name: show-md
description: このマシン（Claude Code が動いているサーバー）にある Markdown ファイルを、GitHub と同じように描画（表・数式・コード）したページとして claude.ai の非公開 Artifact に公開し、リンクを返す。「`progress/docs/progress.md` を見せて」「この md を表示して」のように、人が md を描画した形で読みたいときに使う。行番号つきで、`#L84` で該当の行へ飛べる。中身を Claude が読みたいだけのときは使わず、Read で読む。
---

# show-md

Markdown の本文をビューア（このスキルの `viewer.html`）に埋め込み、Artifact ツールで公開する。描画はブラウザの中で行う（marked・KaTeX の MathML 出力・DOMPurify）。
GitHub の書き方（表、タスクリスト、`` $`...`$ `` と ```` ```math ```` の数式、`$...$`・`$$...$$`）を描画する。ブロックごとに元の行番号を左に出し、
番号を押すと `<元のパス>:<行番号>` をコピーする。リンクの末尾に `#L<行番号>` を付けると、その行を含むブロックへ飛んで印を付ける。

## 手順

1. **パスを決める**
   - 頼まれたパスをそのまま使う（相対パスは今の作業ディレクトリから）。
   - 見つからないときは `find <作業ディレクトリ> -iname '*<名前の一部>*.md'` で探す。候補が 1 つならそれを使い、複数なら一覧を見せて選んでもらう。
   - 「この md」など曖昧なときは、会話で直前に出た md を使う。

2. **公開用のフォルダを作る**（`<skill_dir>` はこのスキルのフォルダ、`<scratchpad>` はセッションの scratchpad ディレクトリ）

   ```bash
   python3 <skill_dir>/prepare.py <md_path> <scratchpad>
   ```

   出力は 1 行の JSON。
   - `"ok": true` → `file_path` と `files` を次の手順で使う。`files` は md が相対パスで指すローカルの画像（`assets/` に写したもの）。空なら渡さない。
     `missing_images` に何かあれば、見つからなかった画像として人に 1 行で伝える。
   - `"ok": false` → `error` の内容を伝えて止める。

   scratchpad がないときは、作業ディレクトリの下の、git に入らない場所（例：`.claude/tmp`）を使う。Artifact の公開元は作業ディレクトリか scratchpad の中でなければならない。

3. **公開する**：Artifact ツールの publish を、次の引数で呼ぶ。
   - `file_path`：JSON の `file_path`
   - `files`：JSON の `files`（空でなければ）
   - `icon`：`"document"`（初回のみ）
   - `description`：`<ホスト名> の <source> を描画して表示するビューア。` のように、元のパスを 1 文で

   同じ md をこの会話ですでに公開していれば、手順 2 をもう一度実行してから同じ `file_path` で publish し直す（URL が変わらない。`prepare.py` は同じ md なら同じフォルダを使う）。

4. **返す**：リンクを 1 行で返す。特定の行を見せたいときは `#L<行番号>` を付けたリンクも添える（例 `https://claude.ai/artifact/<id>#L84`）。
   初回だけ、内容は claude.ai に非公開でアップロードされたこと（開けるのは本人だけ）を一言添える。

## してはいけないこと

- md を HTML に手で書き写さない。必ず `prepare.py` で埋め込む（元の行番号がずれる）。
- `viewer.html` を毎回書き直さない。見た目や機能を変えたいときは `viewer.html` 自体を直す。
