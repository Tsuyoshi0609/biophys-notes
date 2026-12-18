# 進捗 — いまの状態

**LLM が現状を理解し、作業を引き継ぐための文書。** 常に書き換え、古い情報は捨てる（捨てる前に、残す価値のあるものを
`progress/docs/decisions.md`・`progress/policy/`・`progress/plans/` へ移す）。書き方は `.claude/rules/docs.md` の「いまの状態」。200 行以内。

## いま何をしているか

- **段 1 の最初のページ `vectors-matrices` を作り直している。** 構成案（`progress/plans/vectors-matrices.md`）を、読み終えた人ができることだけを分野の用語で書く形に直した。状態は「案」で、人の承認を待っている。

## 直近の結果

- **1 回目の下書き（`math/vectors-matrices.qmd`）は、堅くて分かりにくいと判断された。** 地の文が長く、図が無く、文体が「だ・である」だった。原因は、説明を作る LLM に節・主張・問いの文面まで決めて渡したことにある。
- **スキルを 3 つに分け、構成案とルールを「目的・完成像・条件を渡す」形に直した。** スクリプトのテスト 35 件と `check.py` は通っている。作り直した版で、できるページが良くなるかは、まだ確かめていない。
- **リポジトリを、研究プロジェクトの雛形の形（`progress/`・`docs/`・統合した `.claude/rules/`）にそろえた。**
- **言葉の選び方の決まり（`.claude/rules/wording.md`）と、辞書の語を拾う検査（`check.py` の `wording`）を足した。** 自分で作った短い言い換えのうち、辞書に無いものは検査では拾えない。

## 次にやること

上から順に進める。

- **`vectors-matrices` の構成案の承認をもらう。** 承認されたら `lesson-draft` で説明を作り直し、下書きを差し替える。新しいスキルを成果物で評価する最初の機会になる。
- **`progress/policy/goal.md` と `progress/policy/scope.md` の `〔...〕` を人が埋める。** 目的の理由、持ち帰ってほしいこと、扱わない話題がまだ決まっていない。
- **ほかの下書き 3 ページ（`statmech/detailed-balance.qmd`・`double-well.qmd`・`phase-space.qmd`）を「です・ます」に合わせる。** 作り直すときに一緒に直す。`detailed-balance` にある遷移行列の定義は、マルコフ連鎖のページへ移す。
- **段 1 の次のページ（`markov-chains`）の構成案を書く。** 並びは `progress/plans/series.md`。
