# ファイルの説明

**どのディレクトリとファイルが、何を担うか。** 書き方は `.claude/rules/docs.md`。仕組みの説明は `progress/method.md`、実行方法は `progress/docs/workflow.md` にある。

## サイト

| 場所 | 役割 |
|---|---|
| `README.md` | サイトの説明と準備 |
| `index.qmd` | サイトのトップ（導入と、全ページの目次） |
| `about.qmd` | 「このサイトについて」（目的ごとの読み進め方と、GitHub での連絡の方法） |
| `statmech/`・`thermo/`・`mechanics/`・`quantum/`・`ml/`・`math/` | 部ごとのページ。`index.qmd` は部の入口、`media/` は動画・触れるページ・ページの部品（`<ページ名>/widgets.js`）・描けない画像 |
| `terms/` | 専門用語の索引のページ（中身は印と辞書から自動で入る） |
| `notation/` | 文字の正本（`notation.toml`）と、文字の表のページ |
| `logic/` | 論理グラフのページ |
| `examples/` | 例に使う系の値（`ubf.py`） |
| `media/` | トップで使う画像 |
| `_quarto.yml` | 目次（ページの順）と、組み立ての設定 |
| `_theme/` | 色と見た目。`light.scss`・`dark.scss` は色の役の値、`roles.py` は図のセルが役を名前で引く表。`folds.html` は、畳みの中を指すリンクで来たときに開くスクリプト。`frames.html` は、埋めた触れるページを部品（`data-anchor`）の位置まで動かすスクリプト。`widgets.html` は、ページの触れる部品を組む道具 |
| `_filters/` | 論理グラフ・目次・畳み・用語の英語・索引を本文に入れるフィルタ |
| `_macros.html`・`_macros.tex` | 文字の表から作ったマクロ（手で直さない） |
| `_freeze/` | Python のセルの結果（コミットする） |
| `scripts/` | 作り直す・見る入口（`scripts/README.md`） |
| `requirements.txt` | Python の依存 |
| `.github/workflows/`・`.githooks/` | 公開の Actions と、コミット前・push 前の検査 |

## 構成案と材料（`docs/`。構成案のほかは git に載らない）

| 場所 | 役割 |
|---|---|
| `docs/reports/` | Claude が書いた調査報告とまとめ |
| `docs/notes/` | 人のメモ |
| `docs/plans/` | ページごとの構成案（目的・芯・完成像・約束・条件など）と雛形 `_template.md`。`docs/` の中で、ここだけは git に載る |
| `docs/lessons/` | 経過ファイル: learn-it が作った説明の材料（題ごとのフォルダ）と、learn-it への依頼文（`<名前>.brief.md`） |

## 進め方

| 場所 | 役割 |
|---|---|
| `progress/README.md` | サイトの進め方と、ふだんの使い方 |
| `progress/policy/` | 目的（`goal.md`）と、扱う範囲（`scope.md`） |
| `progress/method.md` | サイトの仕組み |
| `progress/WORDING.json` | 言葉の辞書（決めた呼び方と、索引に載る専門用語の英語・よみ） |
| `progress/plans/series.md` | ページの並びと、各ページの問い |
| `progress/plans/page-graph.toml` | ページどうしの依存（要る知識・根拠の文・理由）。サイトには出さない |
| `progress/plans/reading-paths.toml` | 目的ごとの読む順と、まだ公開していないページの仮の題。「このサイトについて」に出る |
| `progress/docs/progress.md` | いまの状態と次の一手 |
| `progress/docs/decisions.md` | 人が決めたことと理由 |
| `progress/docs/files.md` | この文書 |
| `progress/docs/workflow.md`・`progress/docs/workflow/` | 作業の実行方法 |

## Claude の設定

| 場所 | 役割 |
|---|---|
| `CLAUDE.md` | Claude の入口 |
| `.claude/rules/` | 毎回読み込まれる決まり（読む人のための目標・言葉・共同作業・git・文書・置き場所・文字） |
| `.claude/guides/` | 場面ごとに読む決まり（ページを書く・形・図と色・依存とリンク・決まりの書き方） |
| `.claude/skills/` | スキル（`lesson-plan`・`lesson-draft`・`lesson-review`・`lesson-untangle`・`lesson-publish`・`show-md`・`show-pdf`） |
| `.claude/scripts/` | 検査・文字の表・論理グラフ・ページどうしの依存（`page_graph.py`）・読み進め方（`reading_paths.py`）・索引・構成案・取り込み・読み手に渡す画像（`page_images.mjs`）・1 画面ずつ読ませる・理解の積み上がりを追わせる・余分を見させる・深刻さを決めさせる・版を部品ごとに分解させる・止めるかを決めさせる（`read_along.py`）スクリプトと、そのテスト |
| `.claude/reader.json` | 文脈を持たない読み手に読ませ終えた文章の指紋（`reader.py done` が書く） |
| `.claude/settings.json` | 権限（確認の要る操作と、禁じる操作）と、並行作業の有効化（`research-skills:parallel`） |
