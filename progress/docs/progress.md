# 進捗 — いまの状態

**LLM が現状を理解し、作業を引き継ぐための文書。** 常に書き換え、古い情報は捨てる（捨てる前に、残す価値のあるものを
`progress/docs/decisions.md`・`progress/policy/`・`docs/plans/` へ移す）。書き方は `.claude/rules/docs.md` の「いまの状態」。200 行以内。

## いま何をしているか

- **段 1 の最初のページ `math/vectors-matrices.qmd` を、新しいページの作り方で作り直し、人の見直しを待っている。** 構成案（`docs/plans/vectors-matrices.md`）は「下書き」。
  learn-it の材料（`docs/lessons/2026-12-19-vectors-matrices/`）の筋と順を `import_lesson.py` で写し、`.claude/rules/readability.md` に外れる所だけを直した。

## 直近の結果

- **ページの作り方を、読む人の思考の流れを切らない形に作り直した。** 人の指摘（前置きが長い・定義の箱が重い・否定の囲み・証明が流れに混ざる・先の話題の予告・演習やメタの節・形式の固定しすぎ）を、
  `readability.md`（判断基準）・`structure.md`（動かせない線だけ）・`page.md`・`math.md`・`writing.md`・`media.md` と `lesson-draft` に書いた。
  雛形の 8 節と `check.py` の `structure` は外し、定義・定理は節の終わりの `:::: {.claims}` に畳む（外にあれば `check.py` の `logic` が拾う）。
- **`import_lesson.py` は、learn-it の触れるページの本文を、順のまま markdown にする。** 操作の部品は `data-anchor` の iframe、図とスクリプトが入れる数・表は `<!-- TODO` になる。
  `vectors-matrices` では TODO 43 個・図 1・部品 2・数 54 が出た。
- **図の字体をテーマで決め、セルの警告を検査で拾うようにした。** 前の下書きは、ページのセルの字体の指定が無い字体を含み、`findfont` の警告 232 行がページに出ていた。
  いまはページに 0 行。`check.py` の `output`（`_freeze/` の stderr）と `look`（セルの見た目の設定）、`test_theme.py` の警告なしの描画のテストが止める。
- **埋めた部品は、部品だけが枠に出る。** `_theme/frames.html` が、触れるページの中の部品以外を隠し、枠の高さを部品に合わせる。`src` に `#id` を付けないので、ページを開いたときは先頭のまま。
  部品の写し（`math/media/vectors-matrices/index.html`）の記号と呼び方は、ページに合わせて直した。
- **文脈を持たない読み手に材料とページを並べて読ませ、「材料より読みやすい」との判定を得た。** 挙がった直し（導入で約束した 2 つめの方法を本文で果たす・名付けた後は呼び名でそろえる・
  論理の向きを変えた言い換え・図の行と列のラベル・確かめの問い 2 つ・畳みの題）はページに入れ、一般の形で言えるものは `readability.md` と `media.md` に書いた。
- **このページで使わなくなったブラケット記法（`\bra`・`\ket`・`\braket`・`\sandwich`）と `\onevec` を文字の表から外した。** 表は 3 個（`\Pmat`・`\Expect`・`\indvec`）。
- `check.py` は 0 件、スクリプトのテスト 42 件は通る。

## 次にやること

上から順に進める。

- **`vectors-matrices` の作り直しを人に見てもらう。** 直しを受けたら `lesson-draft` で直し、良ければ `lesson-publish` で公開する（push は頼まれたときだけ）。
- **人に決めてもらうことがある。**
  - ブラケット記法をやめ、確率ベクトルを横の $p$、観測量を縦の $f$ と書いたことでよいか。
  - 埋めた部品（`math/media/vectors-matrices/index.html`）は、確率ベクトルと観測量を色（橙・紫）で分けており、`style.md`（種類は線と地で分ける）と食い違う。写しの色を直すか。
  - `\Pmat` の表の意味（いまは「遷移行列」だが、このページは確率行列に使う）。
  - `page.md` の「新しい部は navbar にも足す」と、`_quarto.yml` の「部は左の目次にだけ出る」の食い違い。
- **`progress/policy/goal.md` と `progress/policy/scope.md` の `〔...〕` を人が埋める。** 目的の理由、持ち帰ってほしいこと、扱わない話題がまだ決まっていない。
- **段 1 の次のページ（`markov-chains`）の構成案を書く。** 並びは `progress/plans/series.md`。
