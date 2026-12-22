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
docs/plans/<名前>.md              1 ページの目的・完成像・条件（構成案）。人が承認する。状態: 案 → 承認 → 材料 → 下書き → 公開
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

1. [.claude/rules/aim.md](.claude/rules/aim.md) — **目指すところ。** 読む人が問いの答えと「なぜ」を自分のものにするまでの、いちばん短い道。場面ごとに読む決まりの表もここにある
   と [.claude/rules/big-picture.md](.claude/rules/big-picture.md) — **心掛け。** 手を動かす前に毎回通す問い
   と [.claude/rules/wording.md](.claude/rules/wording.md)・`progress/WORDING.json` — **言葉の選び方。** どの文章を書くときも
2. `progress/policy/goal.md`・`progress/policy/scope.md` — 目的と、扱う範囲
3. `progress/docs/progress.md` — いまの状態と次の一手。**続きはここから始める**
4. `progress/plans/series.md` と、いま作っているページの構成案
5. ページを書く・直すときは、`aim.md` の「場面ごとに読むもの」で、その場面の決まりだけを読む。一度に全部を読まない
6. 決まり・スキル・依頼文を書く・直すときだけ: `rule-writing.md`・`delegation.md`
7. スクリプト・仕組みを直すときだけ: `progress/method.md`・`progress/docs/files.md`・`progress/docs/workflow.md`

## ルール（`.claude/rules/`）

| ファイル | 要点 |
|---|---|
| [aim.md](.claude/rules/aim.md) | **目指すところは 1 つ: 理解への、いちばん短い道。** 道の長さは、読む人全員が払う手間の合計。消しても手間が増えず、着く先にも着ける要素は外す。文を足してよいのは、手間の合計が減るときだけ。誤らせないことは条件で、長くしてよい理由ではない。場面ごとに読む決まり |
| [big-picture.md](.claude/rules/big-picture.md) | **心掛け。** どの目的と完成像に効くか、読む人の分かり方が変わるか、骨組みは揃っているか、自分が決めてよいか |
| [collaboration.md](.claude/rules/collaboration.md) | 誰が何を決めるか。聞き方（資料を読んでから、推奨する判断 ＋ 不安なところの質問の形で）。決まったことは該当する文書へ、理由は decisions へ |
| [delegation.md](.claude/rules/delegation.md) | **AI への指示の与え方。** 手順でなく目的・完成像・判断基準を渡す。固定するのは越えてはいけない線だけ。評価は成果物でする |
| [rule-writing.md](.claude/rules/rule-writing.md) | ルールの作り方。根本の原因から一般の法則にする。具体例を入れない。判断を仕組みにせず判断基準を書く。1 ファイル 200 行未満、目安は 100 行まで |
| [layout.md](.claude/rules/layout.md) | **何をどこに置くか、足す・消すときにどの文書を直すか。** パスはルートからの相対で、`progress/` を省かない |
| [docs.md](.claude/rules/docs.md) | 文書ごとの役割。**後で誰かが使うものだけを載せ、直しの経緯はコミットのメッセージに。**`docs/` の報告とメモ、`progress/docs/` の書き方。`progress.md` は書き換え、`decisions.md` は章ごとにまとめ直す。md は 1 ファイル 250 行以内 |
| [wording.md](.claude/rules/wording.md) | **言葉の選び方と文の書き方。** 短さより、意味が 1 つに決まること。関係や性質を言う文は、比べるもの・変えるもの・固定するものまで、文を分けて書く。**2 つの意味に読める言葉が無いかを、書く・直すたびに確かめる。** 分野の用語を使い、自分で作った短い言い換えを使わない。揺れのある言葉は `progress/WORDING.json` |
| [readable.md](.claude/rules/readable.md) | **人が読む md と会話をわかりやすく書く。** 主張と根拠を 1 つずつ。見出しに番号・ラベル・日付を付けない |
| [policy.md](.claude/rules/policy.md) | `progress/policy/` の 2 文書の役割。変えるのは人。変えたら 並び → 構成案 → ページ の順に見直す |
| [method.md](.claude/rules/method.md) | サイトの仕組みは `progress/method.md` に書く。仕組みを変えるのは人が決めてから |
| [git-workflow.md](.claude/rules/git-workflow.md) | `main` に直接、確認せずにコミットする。**push は頼まれたときだけ（push は公開になる）。** 公開しないもの、非公開（caliber）の置き場所 |
| [structure.md](.claude/rules/structure.md) | ページの構成: 動かせない線（主張は節の終わりの `.claims`・数はセル・文字はマクロ・TODO を残さない）と自由にするもの。構成案に書くこと（目的・完成像・条件・述べるなら誤ってはいけないこと） |
| [page.md](.claude/rules/page.md) | ページのファイルの形・ファイル名・目次（題の部と「その他」）・番号・下書き。前提・文字・演習・関連する話題の節は置かない |
| [writing.md](.claude/rules/writing.md) | ページの文体（です・ます）・例・図。**専門用語は、本文で意味を定義した所に印を付けて英語を添える（索引に載る）。** 演習・否定の囲みは置かない |
| [readability.md](.claude/rules/readability.md) | **ページの読みやすさ: 読む人の思考の流れを切らない。** 順序は決めず、どの地点でも満たす**通過条件**（行き先がある・話の設定がそろっている・空の箱が無い・一度に出さない・手元の文だけで読める）で縛る。問い・名前と記号・具体と一般・数・式・図・畳み・見出し・入口のページの判断基準 |
| [severity.md](.claude/rules/severity.md) | **見つかった問題がどれだけ深刻か。** いちばん悪いのは、読む人が途中でやめること。3 つの段（止まる・仮置きで進む・滑らかに進む）、骨組みの穴か余白か、図に渡す読み方、**中身の無い名前の数え方と超過の判定** |
| [selection.md](.claude/rules/selection.md) | **何を載せ、何を外すか。** 説明のまとまりごとに、役割・呼んだ言葉・済んでいること・いちばん小さい形・跡を問い、要らない節は、はじめから無かったとして周りごと書き直す。外しすぎの見分け方、長さの見方 |
| [recast.md](.claude/rules/recast.md) | **組み直し: 読む人が最後に持つ理解の形（芯）を先に決め、解釈の手間がいちばん小さい道筋で、そこへ着く。** 説明の手段に優劣を付けず、道筋を比べて選ぶ。表に出すのは出発点と意味が読み取れる形で、導出は畳む。診断と執筆を分けること、用語を守ること |
| [dependency.md](.claude/rules/dependency.md) | **ページどうしの依存を、輪の無い一方向に保つ。** 依存か参照かの判断基準（骨格か・誰が確立したか。推し量って読めるかでは決めない）、判定は読み手（LLM）がして記録する、前のページが説明している言葉と、読む人が根拠を確かめたくなる所にはリンク、予告には要らない |
| [cognitive-load.md](.claude/rules/cognitive-load.md) | **視認性と認知負荷: 役と重さを形で見せる。** 読む人が、読む前に、どれを覚え・追い・飛ばしてよいかを受け取れるか。何が達成された状態か・なぜ要るか・軽くすると失うもの（つながり・条件・要・理解）とその見分け方 |
| [media.md](.claude/rules/media.md) | **表現の形（文・表・箇条・式・図・動画）を、情報の中の関係と読む人のすることで選ぶ判断基準**、触れる部品の判断基準（何に気づくか・量の絵を動かす・結果を絵で）、置き場所と大きさ |
| [math.md](.claude/rules/math.md) | 定義・仮定・補題・定理・証明の書き方（節の終わりの `.claims` に畳む）、**概念の立ち位置（動機・仮定か結果か・芯の式）を本文で示すこと、数・表・図も含めて何から求めたかを先に見せること（解釈は先に言ってよい）**、論理グラフ |
| [rigor.md](.claude/rules/rigor.md) | **定理・証明・式を、5 つの部品（前提・一言の気持ち・具体のスケッチ・主張の輪郭・なぜそうなるかの芯）に分けて編む。** 部品は本文から消さず、厳密な文と途中の計算だけを畳むか出典に任せる。正しい芯の書き方、濃くしすぎたときの引き方 |
| [notation.md](.claude/rules/notation.md) | 文字はマクロで書く。正本は `notation/notation.toml` の 1 つだけ。足す・変えるのは人が決めてから |
| [style.md](.claude/rules/style.md) | 色と見た目（色の役のプリセット・図の色は要素の働きで選ぶ・淡い色は面に、濃い色は線に・白黒にしない・青い文字はリンクだけ・ライブラリの既定の色もテーマの役から） |

## スキルとコマンド

| 種類 | 名前 | すること |
|---|---|---|
| スキル | `lesson-plan` | 説明を作る LLM に渡す「目的・完成像・条件」（構成案）を書く。具体の構成は決めない。人が承認する |
| スキル | `lesson-draft` | 承認された構成案から、learn-it に説明を作らせて、下書きのページにする |
| スキル | `lesson-review` | ページを見た目のまま、文脈を持たない読み手に読ませ、見やすく軽く読めるかと、意味が欠けていないか・要らない説明が残っていないか・ほかのページに輪になって依存していないかを確かめる。**指摘には、軽くても必ず応える。応えるとは困りごとを消すことで、文を足すことではない。困りごとを要素に分解し、互いに違う案を 3 つ以上まっさらな人に出させ、`aim.md` の目指すところで選ぶ（重さは参考）。**直した版は、前の版と伏せて読み比べさせ、勝ち負けでなく部品ごとの強みと弱みを解剖して、次の版を合成する（丸ごと戻さない。点数を付けない）。新しい版ごとに、良くなったかを別の 4 人に決めさせ、改善が止まったらやめる |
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

- **決めるのは人**（目的・扱う範囲・ページの並び・構成案の承認・文字と言葉・後のページが依る約束・公開）。Claude は案を出し、決まったことを書き込む（`collaboration.md`）
- **`progress/docs/progress.md` を区切りごとに更新する。** セッションを終える前には必ず（`docs.md` の「いまの状態」）
- **どの文書も、いまの状態だけを書く。** 経緯は積み重ねず git の履歴に任せ、人が決めた判断の理由は `progress/docs/decisions.md` の合う章に書く
- **ほかの LLM に頼むときは、手順でなく、目的・完成像・条件を渡す**（`delegation.md`）
- **文字は `notation/notation.toml` に従う。** 表に無い文字は、人が決めて表に足してから使う（`notation.md`）
- **ページの数・図の値は計算から出す。** 例に使う系の値は `examples/ubf.py` にだけ書く（`writing.md`）
- **ファイルを足す・変える・消すときは、説明の文書も同じ作業の中で直す**（`layout.md` の「一緒に直す文書」）
- **`docs/` の中身は git で戻せないので、人の確認なしに消さない・移動しない**（`docs.md`）
- **未発表の研究・他人の情報を、ページにも `progress/` にも書かない。** 非公開のページは `advanced/caliber/`（別の非公開の git）にだけ置く（`git-workflow.md` の「公開しないもの」）
- 会話と md は日本語、ページの本文は「です・ます」。コミットの件名は英語
- **push は、その push を頼まれたときだけ行う**（`git-workflow.md`）
