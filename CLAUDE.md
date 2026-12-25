# CLAUDE.md — biophys-notes

**ここは、統計力学・熱力学・解析力学・量子力学・機械学習・数学を定義と導出でつなぐノートのサイトを、人と Claude が協力して作るリポジトリである。**
サイト（Quarto の book）のページ・テーマ・例のコードはルートに置き、`progress/` がそれを導き、記録する。`progress/` は、目的と扱う範囲（`progress/policy/`）・
サイトの仕組み（`progress/method.md`）・ページの並び（`progress/plans/series.md`）・いまの状態と案内（`progress/docs/`）を持つ。
ページごとの構成案は `docs/plans/`、会話でできた報告は `docs/reports/`、人のメモは `docs/notes/`、経過ファイル（learn-it の材料と依頼文）は `docs/lessons/` に置く。
**`docs/` は git に載せない。ただし構成案（`docs/plans/`）だけは、利用者が承認する決まったことなので git に載せる。** `progress/` は決まったことで git に載せる。
サイトの説明と準備は [README.md](README.md)、人向けの進め方の説明は [progress/README.md](progress/README.md)。

公開先は https://tsuyoshi0609.github.io/biophys-notes/ 。`main` に push すると GitHub Actions が check → render → gh-pages に公開する。
**このリポジトリもサイトも公開である。**

**パスはすべて、このファイルのあるディレクトリ（リポジトリのルート）からの相対で書いてある。** Claude Code はルートで起動する（[.claude/rules/layout.md](.claude/rules/layout.md)）。

## 層の関係

```
progress/policy/（goal・scope）   いちばん下の判断基準。人が決める。めったに変えない
   ↓ 変わったときだけ見直す
progress/plans/series.md          どのページを、どの順で作るか
   ↓
docs/plans/<名前>.md              1 ページの骨格（目的・芯・完成像・約束・条件。構成案）。人が承認する。状態: 案 → 承認 → 材料 → 下書き → 公開
   ↓ 説明の材料と依頼文（経過ファイル）は docs/lessons/ に入る
<部>/<名前>.qmd                   ページ

progress/plans/page-graph.toml   ページどうしの依存の記録（輪を作らない。サイトには出さない）
progress/method.md           サイトの仕組み（文字・論理グラフ・例の値・見た目・検査・非公開の版）
notation/notation.toml       使う文字の正本。すべてのページが従う
progress/WORDING.json        言葉の辞書（決めた呼び方と、索引に載る専門用語の英語・よみ）
progress/docs/files.md       ディレクトリとファイルの説明
progress/docs/workflow.md    作業の実行方法とコマンド（細部は progress/docs/workflow/）
progress/docs/progress.md    いまの状態。区切りごとに書き換え、古い情報は捨てる
progress/docs/decisions.md   人が決めた、いま有効な判断と理由
```

## 最初に読む（セッションの始めに、この順で）

`.claude/rules/` の決まりは、毎回すべて読み込まれる。場面ごとの決まりは `.claude/guides/` とスキルの中にあり、その場面でだけ読む。

1. [.claude/rules/reader.md](.claude/rules/reader.md) — **読む人のための目標と、すること。** ページを書く・直す・査読する・構成案を書くときの、ただ 1 つの物差し。場面ごとに読むものの表もここにある
2. `progress/policy/goal.md`・`progress/policy/scope.md` — 目的と、扱う範囲
3. `progress/docs/progress.md` — いまの状態と次の一手。**続きはここから始める**
4. `progress/plans/series.md` と、いま作っているページの構成案
5. スクリプト・仕組みを直すときだけ: `progress/method.md`・`progress/docs/files.md`・`progress/docs/workflow.md`

## 毎回読み込まれる決まり（`.claude/rules/`）

| ファイル | 要点 |
|---|---|
| [reader.md](.claude/rules/reader.md) | **途中でやめさせない・少しずつ積み上げる・理屈を理解させる・道を短くする・誤解を生まない・根拠へ戻れる。** 未確定要素を数え、跳躍と問いの無い手段を見つける。文を足すのは、それで読む人が新しく分かるときで、足したものはその場で使わせる |
| [wording.md](.claude/rules/wording.md) | 言葉の選び方と文の書き方。分野の用語で、指すものが 1 つに決まるように。関係や性質を言う文は、比べるもの・変えるもの・固定するものまで、文を分けて書く |
| [collaboration.md](.claude/rules/collaboration.md) | 誰が何を決めるか。聞き方（推奨する判断 ＋ 不安なところの質問）。手を動かす前に、目的と完成像のどれに効くかを言う |
| [readable.md](.claude/rules/readable.md) | 人が読む md と会話の書き方。主張と根拠を 1 つずつ |
| [docs.md](.claude/rules/docs.md) | 文書ごとの役割。後で誰かが使うものだけを載せ、経緯はコミットのメッセージに |
| [layout.md](.claude/rules/layout.md) | 何をどこに置くか、足す・消すときにどの文書を直すか |
| [git-workflow.md](.claude/rules/git-workflow.md) | `main` に直接コミットする。**push は頼まれたときだけ（push は公開になる）。** 公開しないもの |
| [notation.md](.claude/rules/notation.md) | 文字はマクロで書く。正本は `notation/notation.toml` の 1 つだけ。足す・変えるのは人が決めてから |
| [policy.md](.claude/rules/policy.md) | `progress/policy/` の役割。変えるのは人 |
| [method.md](.claude/rules/method.md) | サイトの仕組みは `progress/method.md` に書く。変えるのは人が決めてから |

## 場面ごとに読む決まり（`.claude/guides/` とスキルの中）

| 場面 | ファイル | 要点 |
|---|---|---|
| ページを書く・組み直す | [page-writing.md](.claude/guides/page-writing.md) | 芯を決め、芯までの理解の鎖を書いてから並べる。主張は部品に分ける。形は情報の関係で選ぶ。載せるかは、新しく言えることで決める |
| ページの形と検査 | [page-format.md](.claude/guides/page-format.md) | 越えてはいけない線（`.claims`・セルの数・マクロ・TODO）、ファイルの形、見出し、例と数、専門用語の印、主張のブロック、構成案の欄 |
| 図・表・部品・色 | [page-figures.md](.claude/guides/page-figures.md) | 図の読み方を図の中に。触れる部品は 1 つのことに気づかせる。色は役で選ぶ |
| 依存とリンク | [page-deps.md](.claude/guides/page-deps.md) | 依存を輪の無い一方向に保つ。判定は読み手がして記録する。根拠を確かめたくなる所にリンク |
| 決まり・スキル・依頼文を書く | [rules.md](.claude/guides/rules.md) | 「何をするか」と短い理由で書く。場面ごとに置き場を分け、重複させない。依頼文は目的・完成像・判断基準・線 |
| 査読する・指摘に応える | スキル `lesson-review` の `checks.md`・`fixing.md` | 読み手の報告から問題の一覧と版ごとの特徴を作る。問題は骨組み（問い・前提・結果）の上の原因に言い直し、ページ全体の計画を立ててから書き直す |

## スキルとコマンド

| 種類 | 名前 | すること |
|---|---|---|
| スキル | `lesson-plan` | 説明を作る LLM に渡す、欠かすことのできない骨格（目的・芯・完成像・約束・条件。構成案）を書く。芯から導けることは読み手に当てはめさせ、具体の構成は決めない。人が承認する |
| スキル | `lesson-draft` | 承認された構成案から、learn-it に説明を作らせて、下書きのページにする |
| スキル | `lesson-review` | ページを見た目のまま、文脈を持たない読み手に読ませる。読み手は初めて読む人・1 画面ずつ読む人・軽くできるかを見る人・正しさと前提を確かめる人・部品ごとに分解する人・読み比べる人の 6 つの役で、ページで起きていることだけを報告する。**問題には必ず応える。応えるとは、問題を生んだ所を骨組みの上で直すこと。** 版ごとの強みと弱みから、まっさらな人にページ全体の計画を 2〜3 通り出させ、計画ごとに 1 人に通して書かせる。回ごとに読み比べさせ、改善しなくなったら、人が決めた回数より前でも止める |
| スキル | `lesson-untangle` | ページどうしの依存の輪を、輪に入ったページ全体を見て、いちばん小さい直しで切る。ほかのページの直しは、予定として見せて了承を待つ |
| スキル | `lesson-publish` | 下書きのページを公開する（頼まれたときだけ。push を兼ねる） |
| スキル | `show-md`・`show-pdf` | md・PDF を claude.ai の非公開のページにして見せる |
| コマンド | `./scripts/render.sh`・`./scripts/render.sh preview` | サイトを作り直す（`_freeze/` を更新）・書きながら見る |
| コマンド | `.venv/bin/python .claude/scripts/check.py` | 決まりを確かめる |
| コマンド | `.venv/bin/python .claude/scripts/reader.py lines <部>/<名前>.qmd` | 1 行 1 文のファイルを作り、書いた人のために、2 つの意味に読めるかを見る言葉と、印の無い用語の候補と、何から求めたかを見る数を並べる |
| コマンド | `.venv/bin/python .claude/scripts/reader.py size <部>/<名前>.qmd --against <前の版の qmd>` | 直した後に、どの節が長くなったかを見る |
| コマンド | `.venv/bin/python .claude/scripts/page_graph.py show` | ページどうしの依存と、輪があるか |
| コマンド | `.venv/bin/python .claude/scripts/plans.py status` | どのページが何を待っているか |

ほかのコマンドと、成功の確かめ方は [progress/docs/workflow.md](progress/docs/workflow.md)。

## 守ること

- **決めるのは人**（目的・扱う範囲・ページの並び・構成案の承認・文字と言葉・後のページが依る約束・公開）。Claude は案を出し、決まったことを書き込む（`.claude/rules/collaboration.md`）
- **`progress/docs/progress.md` を区切りごとに更新する。** セッションを終える前には必ず（`.claude/rules/docs.md` の「いまの状態」）
- **どの文書も、いまの状態だけを書く。** 経緯は積み重ねず git の履歴に任せ、人が決めた判断の理由は `progress/docs/decisions.md` の合う章に書く
- **ほかの LLM に頼むときは、手順でなく、目的・完成像・条件を渡す**（`.claude/guides/rules.md`）
- **文字は `notation/notation.toml` に従う。** 表に無い文字は、人が決めて表に足してから使う（`.claude/rules/notation.md`）
- **ページの数・図の値は計算から出す。** 例に使う系の値は `examples/ubf.py` にだけ書く（`.claude/guides/page-format.md`）
- **ファイルを足す・変える・消すときは、説明の文書も同じ作業の中で直す**（`.claude/rules/layout.md` の「一緒に直す文書」）
- **`docs/` の中身は git で戻せないので、人の確認なしに消さない・移動しない**（`.claude/rules/docs.md`）
- **未発表の研究・他人の情報を、ページにも `progress/` にも書かない。** 非公開のページは `advanced/caliber/`（別の非公開の git）にだけ置く（`.claude/rules/git-workflow.md` の「公開しないもの」）
- 会話と md は日本語、ページの本文は「です・ます」。コミットの件名は英語
- **push は、その push を頼まれたときだけ行う**（`.claude/rules/git-workflow.md`）
