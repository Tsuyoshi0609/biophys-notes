# biophys-notes

統計力学・量子力学・数学・発展を定義と導出でつなぐノートのサイト（Quarto の book）。公開先は https://tsuyoshi0609.github.io/biophys-notes/ 。
main に push すると GitHub Actions が check → render → gh-pages に公開する。

## 作業の流れ（スキル `.claude/skills/lesson/`）

ページは 1 枚ずつ、構成案 → 利用者の確認 → learn-it（裏で、文脈なし）→ 見直し → ページ → 公開 の順に作る。
途中の状態は `_plans/<名前>.md` の「> 状態:」にある。会話を消したあとは `/lesson status` で、どのページが何を待っているかが分かる。
並び（段 1〜3 の 18 ページ）は `_plans/series.md`。

| 段 | 打つもの | 誰が |
|---|---|---|
| 構成を立てる | `/lesson plan <名前>` | このセッションの LLM（`.claude/rules/structure.md` に従う） |
| 確かめる | 構成案への直しを言う。良ければ「それで良い」 | 利用者 |
| 材料を作る | `/lesson learn <名前>`（承認のあと） | learn-it を裏のエージェントで。渡すのは `plans.py brief` の依頼文だけ |
| 見直す | `/lesson review <名前>` | このセッションの LLM。足りなければ learn-it をもう 1 回 |
| ページにする | `/lesson import <名前>` | このセッションの LLM |
| 公開する | `/lesson publish <ページ>` | 利用者が頼んだとき（push を兼ねる） |

## 決まり（.claude/rules/）

決まり・スキル・雛形を書く・直すときは、先に `rule-writing.md` を読む。

| ファイル | 中身 |
|---|---|
| `rule-writing.md` | ルールの作り方: 根本の原因から一般の法則にする・特定の場合だけの対策を入れない・起きた問題を例に使わない・判断を仕組みにせず判断基準を書く |
| `structure.md` | 構成: 節は目標と結果で閉じる・確かめの問い・関連する話題・導入と結論。構成案に書くこと |
| `page.md` | ページの雛形・ファイル名・目次・番号・下書き |
| `notation.md` | 文字はマクロで書く・付け替え方・ページをまたぐ参照 |
| `writing.md` | 文体・例・演習・図 |
| `readability.md` | 読みやすさ: 問いが先・式の読み方と意味と使い道・境目・書き手の帳簿を本文に出さない。構成案・見直し・ページにする段で読む |
| `math.md` | 定義・仮定・補題・定理・証明の書き方、導出を辿れること、論理グラフ |
| `media.md` | 動画・触れるページ・画像の置き場所と大きさ |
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
