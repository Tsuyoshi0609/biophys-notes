# 作り直して確かめる

サイトを作り直し、決まりの検査とスクリプトのテストを通す。

## 前提

環境ができている（`README.md`）。Quarto が入っている。

## 実行

```bash
./scripts/render.sh                                             # 作り直す（Python のセルを実行し、_freeze/ を更新する）
./scripts/render.sh preview --no-browser --port 4321            # 書きながら見る
./scripts/render.sh preview --no-browser --host 0.0.0.0 --port 4321   # 同じ Wi‑Fi のほかの端末からも見る
./scripts/render.sh preview --profile private                   # 非公開のページも入れて見る（未確認）
.venv/bin/python .claude/scripts/notation_build.py              # notation.toml を直したあと、文字の表を作り直す
.venv/bin/python .claude/scripts/check.py                       # 決まりを確かめる
.venv/bin/python .claude/scripts/reader.py lines <部>/<名前>.qmd   # 1 行 1 文にして、2 つの意味に読めるかを見る言葉と、印の無い用語の候補を並べる
node .claude/scripts/page_images.mjs <部>/<名前>.html <出力のフォルダ>   # ページを見た目のまま画像にする（読み手に渡す。式と console の誤り・横のはみ出しも出す）
.venv/bin/python -m unittest discover -s .claude/scripts/tests  # スクリプトのテスト
```

## 出力

- `_site/`（公開の版。git で追わない）
- `_freeze/`（Python のセルの結果。コミットする）
- `_macros.html`・`_macros.tex`・`notation/_table.md`（文字の表から作ったもの）

## 確かめ方

`check.py` の最後の行が「問題 0 件」になる。テストが `OK` で終わる。プレビューは `http://localhost:4321/<部>/<名前>.html` で開ける。
