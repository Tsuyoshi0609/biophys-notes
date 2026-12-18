# biophys-notes

統計力学・量子力学・数学・発展を定義と導出でつなぐノートのサイト（Quarto の book）。公開先は https://tsuyoshi0609.github.io/biophys-notes/ 。
main に push すると GitHub Actions が check → render → gh-pages に公開する。

## 作業の流れ（スキルは 3 つ。`.claude/skills/`）

ページは 1 枚ずつ作る。途中の状態は `_plans/<名前>.md` の「> 状態:」にあり、会話を消したあとは `plans.py status` で、どのページが何を待っているかが分かる。
並び（段 1〜3 の 18 ページ）は `_plans/series.md`。

| スキル | 達成する状態 | 打つもの |
|---|---|---|
| `lesson-plan` | 説明を作る LLM に渡す「目的・完成像・条件」が書かれ、利用者が承認している（具体の構成は決めない） | `/lesson-plan <名前>` |
| `lesson-draft` | 承認された構成案の完成像を満たす下書きのページが、プレビューで読める（説明は learn-it が文脈なしで作る） | `/lesson-draft <名前>` |
| `lesson-publish` | ページが公開され、URL が 200 を返す（利用者が頼んだときだけ。push を兼ねる） | `/lesson-publish <ページ>` |

## 決まり（.claude/rules/）

決まり・スキル・雛形を書く・直すときは、先に `rule-writing.md` を読む。スキルと、別のエージェントへの依頼文は `delegation.md` に従う。

| ファイル | 中身 |
|---|---|
| `rule-writing.md` | ルールの作り方: 根本の原因から一般の法則にする・特定の場合だけの対策を入れない・起きた問題を例に使わない・判断を仕組みにせず判断基準を書く |
| `delegation.md` | AI への指示の与え方: 手順でなく目的・完成像・判断基準を渡す・固定するのは越えてはいけない線だけ・評価は成果物でする |
| `structure.md` | 構成: 固定する骨組みと自由にするもの・良い構成の判断基準。構成案に書くこと（目的・完成像・条件） |
| `page.md` | ページの雛形・ファイル名・目次・番号・下書き |
| `notation.md` | 文字はマクロで書く・付け替え方・ページをまたぐ参照 |
| `writing.md` | 文体（です・ます）・例・演習・図 |
| `readability.md` | 読みやすさ: 問いが先・式の読み方と意味と使い道・境目・書き手の帳簿を本文に出さない・文を足す前に図か表 |
| `math.md` | 定義・仮定・補題・定理・証明の書き方、導出を辿れること、論理グラフ |
| `media.md` | 図・表・動画をいつ使うかの判断基準、置き場所と大きさ |
| `style.md` | 色と見た目（青はリンクだけ・緑は目印だけ・ライブラリの既定の色もテーマの役から） |
| `publish.md` | コミット・push・公開しないもの・非公開（caliber）の置き場所 |

## コマンド

| したいこと | コマンド |
|---|---|
| 書きながら見る | `./scripts/render.sh preview` |
| 非公開（caliber）も入れて見る | `./scripts/render.sh preview --profile private` |
| 作り直す（Python のセルを実行し `_freeze/` を更新） | `./scripts/render.sh` |
| 文字の表を作り直す | `.venv/bin/python .claude/scripts/notation_build.py` |
| 決まりを確かめる | `.venv/bin/python .claude/scripts/check.py` |
| 構成案の状態を見る | `.venv/bin/python .claude/scripts/plans.py status` |
| learn-it の依頼文を作る | `.venv/bin/python .claude/scripts/plans.py brief <名前>` |
| learn-it の出力を取り込む | `.venv/bin/python .claude/scripts/import_lesson.py <フォルダ> --part <部> --plan _plans/<名前>.md [--after <ページ>]` |
| スクリプトのテスト | `.venv/bin/python -m unittest discover -s .claude/scripts/tests` |

## 論理グラフ・例・非公開

- 論理グラフは render のたびに `.claude/scripts/logic_build.py`（`_quarto.yml` の pre-render）が `_logic/graph.json` に作り、`_filters/logic.lua` が本文に入れる。全体は `logic/index.qmd`
- 例に使う系の値は `examples/ubf.py`（3 状態）だけに書く。テストは `.claude/scripts/tests/test_ubf.py`
- caliber は `advanced/caliber/`（別の非公開の git。このリポジトリでは gitignore）。根の `_quarto-private.yml` はその中への symlink。
  公開の render（Actions を含む）には caliber のページも名前も入らない
