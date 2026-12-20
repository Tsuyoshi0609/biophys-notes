# 置き場所とパス

**ファイルを作る前に、ここで置き場所を決める。足す・変える・消すときは、説明の文書も同じ作業の中で直す。**

## 置き場所

| 場所 | 置くもの | git |
|---|---|---|
| `<部>/`（`statmech/`・`thermo/`・`mechanics/`・`quantum/`・`ml/`・`math/`） | サイトのページ（`page.md`）。`<部>/media/` に動画・触れるページ・描けない画像（`media.md`） | 載せる |
| `terms/`・`notation/`・`logic/` | 索引のページ、文字の正本と表のページ、論理グラフのページ | 載せる |
| `examples/` | 例に使う系の値。ページの数はここから計算する | 載せる |
| `_theme/`・`_filters/`・`_quarto.yml` | 見た目と組み立て | 載せる |
| `scripts/` | 作り直す・見る入口 | 載せる |
| `.claude/scripts/` | 検査・文字の表・論理グラフ・構成案・取り込みのスクリプトとテスト | 載せる |
| `progress/` | 目的・仕組み・ページの並び（`progress/plans/series.md`）・ページどうしの依存（`progress/plans/page-graph.toml`）・進捗・判断の記録 | 載せる |
| `docs/plans/` | ページごとの構成案（`<名前>.md`）と雛形（`_template.md`）。利用者が承認する決まったことなので、`docs/` の中で例外として git に載せる | 載せる |
| `docs/reports/` | Claude との会話でできた調査報告・まとめ（「調査して」「意見をまとめて」の答え） | 載せない |
| `docs/notes/` | 人のメモ。Claude は頼まれない限り書き換えない | 載せない |
| `docs/lessons/` | 経過ファイル: learn-it が作った説明の材料（題ごとのフォルダ）と、learn-it への依頼文（`<名前>.brief.md`）。Claude は材料を読むだけで、中を直さない | 載せない |
| `advanced/caliber/` | 未発表の研究のページ（別の非公開の git。`git-workflow.md` の「公開しないもの」） | このリポジトリでは追わない |

`docs/` は、構成案（`docs/plans/`）のほかは git に載せない。載せるファイルは人が決め、`.gitignore` に例外（例 `!/docs/reports/<話題>.md`）を足す。
`docs/` と `progress/` の中は、サイトのページとして読まれない（`.claude/scripts/pages.py` の `SKIP_DIRS`）。

ディレクトリとファイルの役割は `progress/docs/files.md` にある。

## 一緒に直す文書

git に載るものは、同じコミットに入れる。

| 変えたもの | 直す文書 |
|---|---|
| ページを足した・名前を変えた・消した | `_quarto.yml` の目次（`page.md`）。構成案があれば、その状態（`plans.py set`） |
| `scripts/` のスクリプトを足した・名前や入出力を変えた・消した | `scripts/README.md` |
| ディレクトリを足した・役割を変えた・消した | `progress/docs/files.md` |
| 実行の順やコマンドを変えた | `progress/docs/workflow/` の該当ページ（カテゴリが変わるなら `progress/docs/workflow.md` も） |
| サイトの仕組み（文字・論理グラフ・例・検査・非公開の版）を変えた | `progress/method.md` |
| 環境の作り方を変えた・サイトの説明が古くなった | `README.md` |
| 文字を足した・変えた | `notation/notation.toml`（変えたなら、図のセルも。`notation.md`） |
| ページで新しい専門用語を定義した | `progress/WORDING.json`（`yomi` と `en`。`writing.md` の「専門用語に英語を添える」） |
| ページの文章を変えた・ページの名前を変えた | `progress/plans/page-graph.toml`（読み手の判定を写す。`dependency.md`） |
| 言葉の呼び方を決めた・変えた | `progress/WORDING.json`（変えたなら、使っているページと文書もすべて。`wording.md`） |
| 決まり・スキルを足した・変えた・消した | `CLAUDE.md` の表 |

作業の終わりに、`scripts/` のファイルの一覧と `scripts/README.md` を見比べる。

## パスの書き方

**ルール・スキル・文書に書いたパスは、すべてリポジトリのルート（`CLAUDE.md` のあるディレクトリ）からの相対である。**

- **`progress/` を省かない。** ルートの `docs/` は材料、`progress/docs/` は進捗と案内で、別のものである
- `progress/` の中の文書でも、書くパスはルートからの相対。md のリンク（`[...](...)`）だけは、そのファイルからの相対
- ルールの中で `math.md`・`docs.md` のように名前だけを書いたときは、`.claude/rules/` のルールを指す
- Claude Code はリポジトリのルートで起動する。コマンドはルートで打つ
- 人に示すパスも、ルートからの相対で書く（クリックして開けるように）。行は `math/vectors-matrices.qmd:42` の形
