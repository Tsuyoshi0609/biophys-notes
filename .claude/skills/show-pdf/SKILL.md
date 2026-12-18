---
name: show-pdf
description: このマシン（Claude Code が動いているサーバー）にある PDF を、人が読めるビューアとして claude.ai の非公開 Artifact に公開し、リンクを返す。「`path/to/file.pdf` を見せて」「この PDF を開いて」「PDF を表示して」のように、人が PDF を目で見たいときに使う。pdf-viewer:view-pdf（display_pdf）もあるときは、こちらを優先する。remote-control 経由だと、あちらのビューアは人の画面に表示されないため。PDF の中身を要約・抽出したいだけのときは使わず、Read で読む。
---

# show-pdf

PDF.js のビューア（このスキルの `viewer.html`）と PDF のコピーをまとめ、Artifact ツールで公開する。PDF は会話を通さず、ディスクから直接アップロードされる。

## 手順

1. **パスを決める**
   - 頼まれたパスをそのまま使う（相対パスは今の作業ディレクトリから）。
   - 見つからないときは、`find <作業ディレクトリ> -iname '*<名前の一部>*.pdf'` で探す。候補が 1 つならそれを使い、複数なら一覧を見せて選んでもらう。
   - 「この PDF」など曖昧なときは、会話で直前に出た PDF を使う。

2. **公開用のフォルダを作る**（`<skill_dir>` はこのスキルのフォルダ、`<scratchpad>` はセッションの scratchpad ディレクトリ）

   ```bash
   python3 <skill_dir>/prepare.py <pdf_path> <scratchpad>
   ```

   出力は 1 行の JSON。
   - `"ok": true` → `file_path` と `files` を次の手順で使う。
   - **15MB（Artifact の上限）を超える PDF は、`prepare.py` が自動で縮める**（Ghostscript で画像の解像度を `/printer` 300 dpi → `/ebook` 150 dpi → `/screen` 72 dpi の順に落とし、14MB 以下に収まった最初のもの）。元の PDF は変えない。縮めたときは JSON の `compressed` に使った設定、`published_size` に縮めた後の大きさが入る。
   - `"ok": false` → `error` の内容を伝えて止める（`gs` が無い、または `/screen` でも収まらない）。必要ならページを分ける（`qpdf --pages`）などを提案する。

   scratchpad がないときは、作業ディレクトリの下の、git に入らない場所（例：`.claude/tmp`）を使う。Artifact の公開元は作業ディレクトリか scratchpad の中でなければならない。

3. **公開する**：Artifact ツールの publish を、次の引数で呼ぶ。
   - `file_path`：JSON の `file_path`
   - `files`：JSON の `files`（`{"doc.pdf": "<…>/doc.pdf"}`）
   - `icon`：`"document"`（初回のみ）
   - `description`：`<ホスト名> の <source> を表示するビューア。` のように、元のパスを 1 文で

   同じ PDF をこの会話ですでに公開していれば、同じ `file_path` で publish し直す（URL が変わらない）。`prepare.py` は同じ PDF なら同じフォルダを使うので、手順 2 をもう一度実行してから publish すれば最新の PDF になる。

4. **返す**：リンクを 1 行で返す。初回だけ、PDF は claude.ai に非公開でアップロードされたこと（開けるのは本人だけ）を一言添える。
   `compressed` が null でなければ、表示用に縮めた写しであること（設定と元の大きさ → 縮めた後の大きさ）を一言添える。図が粗く見えることがあるため。

## してはいけないこと

- PDF を Read や cat で会話に読み込んで渡さない（重く、文字化けする）。必ず `files` でファイルとして渡す。
- `viewer.html` を毎回書き直さない。見た目や機能を変えたいときは `viewer.html` 自体を直す。
