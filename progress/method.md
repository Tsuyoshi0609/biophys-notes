# サイトの仕組み

**qmd のページと、文字の表・例の値・主張の間の参照から、Quarto が公開のサイトを組み立てる。** ページを書く人が守る決まりは `.claude/rules/` にあり、ここには仕組みそのものを書く。
実行のコマンドは `progress/docs/workflow.md`、ファイルの役割は `progress/docs/files.md` にある。書き方は `.claude/rules/method.md`。

## 全体の流れ

ページ（`<部>/<名前>.qmd`）を書き、`./scripts/render.sh` で作り直すと `_site/` ができる。`main` に push すると、GitHub Actions が検査をして作り直し、`gh-pages` に公開する。
Actions は Python を動かさない。Python のセルの結果は、手元で作り直したときに `_freeze/` に入り、それをコミットして使う。

## 文字

**文字の正本は `notation/notation.toml` の 1 つだけである。** `.claude/scripts/notation_build.py` が、そこから MathJax のマクロ（`_macros.html`）・TeX のマクロ（`_macros.tex`）・サイトの文字の表（`notation/_table.md`）を作る。
ページは文字そのものでなくマクロで書くので、表の 1 行を直して作り直せば、全ページの文字が付け替わる。
**表には、ページが使う文字だけを置き、ページを書きながら足していく。** 文字の表のページには、文字ごとに初めて使う公開のページが出る。どのページも使っていない文字は `check.py` が拾う。決まりは `.claude/rules/notation.md`。

## 論理グラフ

**主張（定義・仮定・法則・定理など）の間の参照が、そのまま依存の辺になる。** 作り直すたびに `.claude/scripts/logic_build.py`（`_quarto.yml` の pre-render）が全ページを読んで `_logic/graph.json` を作り、
`_filters/logic.lua` が、主張に依る仮定を添え、別のページの主張への参照をページ名つきのリンクにする。全体の図は `logic/index.qmd` にある。決まりは `.claude/guides/page-format.md`。
ページでは、主張は節の終わりの `:::: {.claims}` にまとめて置かれ、`logic.lua` が証明・途中の式（`.fold`）と一緒に `<details>` に畳む。読む流れには地の文だけが残る。
`.claims` の外の主張は `check.py` が拾う。畳みの中を指すリンクで来たら、`_theme/folds.html` が開いて見せる。

## ページどうしの依存

**どのページを先に読むかは、`progress/plans/page-graph.toml` に記録し、輪の無い有向グラフに保つ。** 論理グラフとは別のもので、サイトには出さない。論理グラフは主張の参照から自動でできるが、こちらは、読み手（LLM）が判断基準（`.claude/guides/page-deps.md`）で判定した結果を書く。
`.claude/scripts/page_graph.py` の `pack` が、1 ページ分の判定の材料と依頼文を作る。判断基準は `.claude/guides/page-deps.md` から、読む人が前から知っていると見てよいかの決め方は `progress/policy/scope.md` から写すので、決まりを直せば、次の依頼から変わる。
まだ判定していないページは、構成案の「前提」の欄を仮の依存として数え、輪になる構成案は `plans.py set <名前> 承認` が止める。公開のページの輪・古くなった判定・リンクの抜けは、`check.py` の `graph` が止める。
輪ができたときの直し方は、スキル `lesson-untangle` にある。

## 専門用語と索引

**本文で用語の意味を定義した所に付けた印 `[**用語**]{.term}` が、英語と索引の行き先になる。** 日本語の呼び名・よみ・英語は、辞書（`progress/WORDING.json`）の `yomi` のある語にだけ書く。
作り直すたびに `logic_build.py` が、`.claude/scripts/terms.py` で公開のページの印を集め、五十音順とアルファベット順に並べて `_logic/graph.json` に書く。
`logic.lua` が、印を「用語（English）」にし、`terms/index.qmd` の `::: {.term-index}` に 2 つの並びと、日本語と英語を切り替えるボタン・検索の欄を置く。
検索は、日本語・ひらがな・英語のどれでも当たり、選んだ言葉はブラウザが覚える。印の場所と辞書の抜けは `check.py` の `term` が拾う。決まりは `.claude/guides/page-format.md` の「専門用語の印」。

## トップの目次

**トップページの目次は、`_quarto.yml` の並びから自動で作る。** `logic_build.py` が、部（入口に `::: {.part-pages}` を置いたフォルダ）ごとにページを集めて `_logic/graph.json` に書き、
`logic.lua` が `::: {.site-contents}` の所に並べる。ページを足しても、トップを直さずに済む。ページの無い部は「準備中」と出る。

## 読み進め方

**「このサイトについて」の「読み進め方」は、`progress/plans/reading-paths.toml` から自動で作る。** 道ごとに、関心・終わりに答えられる問い・通るページの名前と、そこで答える問いを書く。道に何を入れるかの判断基準も、同じファイルの頭にある。まだ公開していないページの仮の題も、同じファイルに書く。
`.claude/scripts/reading_paths.py` が、公開したページ（目次にあり、下書きでない）には題とリンクを、ほかには仮の題を入れ、`logic_build.py` が `_logic/graph.json` に書く。`logic.lua` が `::: {.reading-paths}` の所に、道ごとに畳んで並べる。リンクの無いページは「作成予定」と出る。
`check.py` の `path` は、公開したのに残っている仮の題・題の無いページ・判定した依存（`page-graph.toml`）に合わない順を拾う。道に無い前提は拾わない。本文のリンクから戻れるからである。問いがつながっているか、要らないページが無いかは拾えない。

## 例の値

**例に使う系の値は `examples/ubf.py` にだけ書く。** ページの数は、セルがここから計算して出す。値は、読む人に見せる計算が短い小数で終わるように選び、
計算は分数で厳密にして、見せる段で `dec` が小数の文字にする（短い小数で書けない値は `dec` が止める）。有理数で閉じない値だけは `approx` が桁を決めて丸める。値を変えると、`.claude/scripts/freeze_examples.py` が `_freeze/` を古いと判定し、作り直しを求める。

## 見た目

**色の値は `_theme/light.scss`・`_theme/dark.scss` にだけ書く。** 色は役（背景・文字・補足・面・線・リンク・メイン・サブ・アクセント・種類の色）のプリセットで、
メイン・サブ・アクセントは面に塗る淡い色と、線と輪郭に使う同じ色相の濃い色（`-strong`）の組である（淡い色の線は白い地に溶ける）。
CSS は `_theme/common.scss` が役から Bootstrap の変数・CSS の変数（`--c-main` など）・部品のクラス（`r-main` など）を作り、
Python の図は `_theme/roles.py` の `R` で役を名前で引く（面は `R.main`、線は `R.line("main")`）。
式の中の印は `\class{m-accent}{…}` で、`common.scss` がその部分の下に役の色の面を敷く。色を言わない系列の既定と字体は、`.claude/scripts/theme_build.py` が作り直しの前にテーマから `matplotlibrc` を作って決める。
字体は日本語の字体を `font.sans-serif` に並べ、機械に入っている最初のものが使われる。ページのセルは見た目を設定しない（`check.py` の `look`）。決まりは `.claude/guides/page-figures.md`。

## ページを作る流れ

**1 ページごとに、構成案（`docs/plans/<名前>.md`）の状態が 案 → 承認 → 材料 → 下書き → 公開 と進む。** 説明の材料は learn-it が `docs/lessons/` に作り、それをページにする。
`.claude/scripts/import_lesson.py` は、learn-it の触れるページの本文を、筋と順のまま pandoc で markdown にして下書きにする。雛形の節には振り分けない。
操作の部品は触れるページを埋める iframe（`data-anchor` で部品を指し、`_theme/frames.html` が中だけを動かす）に、図とスクリプトが入れる数は `<!-- TODO` になり、残っている間は公開できない。
部品には、`.claude/guides/page-figures.md` の「触れる部品」の判断基準で見る TODO が付く。満たさない部品は、`_theme/widgets.html` の道具（引いて動かす棒・点を引いて作る経路・時刻ごとの折れ線・2 本の棒をつなぐ帯・先を引いて動かす平面の矢印・✓ と ✗ の一覧・ボタン）で
`<部>/media/<ページ名>/widgets.js` に作り直し、値はセルが `<script type="application/json">` に書いて渡す。
スキルは `lesson-plan`・`lesson-draft`・`lesson-review`・`lesson-untangle`・`lesson-publish` の 5 つ（`.claude/skills/`）。

## 検査

**`.claude/scripts/check.py` が、決まりのうち機械で確かめられるものを確かめる。** コミットの前（`.githooks/pre-commit`）と Actions で走り、0 件でなければ止まる。
確かめる内容は、スクリプトの頭の一覧にある。呼び方の決まり（`progress/WORDING.json`）は、ページの部品の文字も見る。セルの警告（stderr）は `_freeze/` の出力から拾う（`output`）。ページにそのまま出るためである。

**見やすく軽く読めるか、意味が欠けていないかは、人の代わりの読み手が実際に読んで確かめ、機械は読ませ忘れだけを止める**（スキル `lesson-review`）。`.claude/scripts/page_images.mjs` が、ページを見た目のまま画像にし（パソコンと電話の幅。図と部品の途中では切らない）、読み手はそれを読む。枠の右で切れて見えない式の数と位置も出す。埋めた図は、読み込みと高さ合わせが終わるまで待ってから撮り、30 秒で終わらなければ撮らずに止まる。
`.claude/scripts/read_along.py` は、画面を 1 枚ずつ渡して、書き終えるまで次を見せない。最後まで読んだ人は、足りなかったものを後の答えで埋めてから思い出すからである。
同じスクリプトの `trim` は、それぞれの文がページの問いへ向かう段を運んでいるかを、別の LLM に見させる。初めて読む人（`brief-first.md`）は、全体を通して読み、段落ごとに渡されたものと当てにされたものを記録する。正しさと前提を確かめる人（`brief-check.md`）は、元のファイルと正しい事実の一覧から、ページの論の骨組み（問い・前提・結果）を書き出し、誤って信じさせる所と、ほかのページへの依存（`page_graph.py pack` の材料）を判定する。**読み手は、ページで起きていることだけを報告し、直し方は書かない。** 直すのは、報告を受けたセッションで、問題を骨組みの上の原因に言い直し、版ごと・部品ごとの特徴をまとめ、まっさらな LLM に、ページ全体の計画を 2〜3 通り出させ（`brief-plan.md`。節ごとに入れる要素・その時点で読む人が分かっていることと疑問・参考の版から真似する性質と字数の目安）、計画ごとに別の LLM 1 人に、参考の版を見せずにページを頭から通して書かせる（`brief-recast.md`。考え方は `.claude/guides/page-writing.md`）。書いた人の骨組みと、確かめる人がページから書き出した骨組みが食い違う所が、意図がページに出ていない所である。
`dissect` は、いくつかの版を別の 2 人に読む順を入れ替えて読ませ、版ごと・部品ごとに働いた所と重い所を書かせる。どれも選ばせない。`better` は、止めるかを決める。別の 4 人に、新しい版と基準の版（改善が最後に確かめられた版）を伏せて選ばせ、3 人以上が新しい版なら「改善した」、ほかは「改善していない」と出す。人が回数を決めていないときに走らせ、どの新しい版も改善していなければ作業をやめる。どちらの読み手にも計画は見せず、完成品だけで決めさせる。
`.claude/scripts/reader.py` の `size` は、節ごとの長さを前の版と並べる。合否は出さない。増えた所の得を、直した人に言わせるためである。
`.claude/scripts/reader.py` の `lines` は、書いた人のために、別の用語の一部にもなっている短い言葉と、呼び名を決めているのに用語の印の無い言葉を並べる。読ませ終えた文章の指紋（リンクの有無では変わらない）を `done` が `.claude/reader.json` に書き、push の前（`.githooks/pre-push`）の `gate` が、公開済みから文章の変わったページに記録があるかを見る。
記録は「この文章を読ませた」ことしか言えない。指摘をどう直したかは、直した人が報告する。

## 非公開の版

**未発表の研究のページは、別の非公開の git（`advanced/caliber/`）に置き、このリポジトリでは追わない。** ルートの `_quarto-private.yml` はその中への symlink で、
`--profile private` を付けて作り直したときだけ、非公開のページを含む `_site-private/` ができる。公開の作り直しには、非公開のページも名前も入らない。
