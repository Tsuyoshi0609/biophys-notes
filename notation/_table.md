<!-- notation_build.py が notation/notation.toml から作る。手で直さない -->

## 確率過程

| 文字 | 意味 | 初めて使うページ | 補足 |
|:-:|---|---|---|
| $\Pmat$ | 確率行列 | [マルコフ連鎖](../statmech/markov-chains.qmd) | マルコフ連鎖では、遷移行列 |
| $\stateat{t}$ | 時刻 t の状態（確率変数） | [マルコフ連鎖](../statmech/markov-chains.qmd) |  |
| $\probvec{t}$ | 時刻 t の確率ベクトル | [マルコフ連鎖](../statmech/markov-chains.qmd) | p(0) は初期分布 |
| $\probcomp{i}{t}$ | 時刻 t に状態 i にいる確率 | [マルコフ連鎖](../statmech/markov-chains.qmd) |  |
| $\Joint$ | 同時分布を並べた行列 | [2 つの時刻の同時分布](../statmech/joint-distribution.qmd) | 行は時刻 0 の状態、列は k ステップ後の状態 |
| $\jointcomp{i}{j}$ | 時刻 0 に状態 i にいて、k ステップ後に状態 j にいる確率 | [2 つの時刻の同時分布](../statmech/joint-distribution.qmd) |  |
| $\statdist$ | 定常分布 | [ペロン–フロベニウスの定理](../statmech/perron-frobenius.qmd) | 行ベクトル。遷移行列を右から掛けても変わらない確率ベクトル |
| $\lagtime$ | ラグ時間（1 ステップの時間の長さ） | [固有値と緩和の時間尺度](../statmech/spectrum-timescales.qmd) |  |
| $\relaxtime{a}$ | 緩和時間 | [固有値と緩和の時間尺度](../statmech/spectrum-timescales.qmd) | 番号 a は、固有値の番号と同じ。英語では implied timescale とも呼ぶ |

## 数学

| 文字 | 意味 | 初めて使うページ | 補足 |
|:-:|---|---|---|
| $\Expect$ | 期待値 | [固有値と緩和の時間尺度](../statmech/spectrum-timescales.qmd) |  |
| $\Prob$ | 確率 | [マルコフ連鎖](../statmech/markov-chains.qmd) |  |
| $\sqmat$ | 一般の正方行列 | [ペロン–フロベニウスの定理](../statmech/perron-frobenius.qmd) |  |
| $\eigval$ | 固有値 | [ペロン–フロベニウスの定理](../statmech/perron-frobenius.qmd) | 番号 a は、絶対値が大きい順に 1 から付ける |
| $\righteig$ | 右固有ベクトル（列ベクトル） | [ペロン–フロベニウスの定理](../statmech/perron-frobenius.qmd) |  |
| $\lefteig$ | 左固有ベクトル（行ベクトル） | [ペロン–フロベニウスの定理](../statmech/perron-frobenius.qmd) |  |
| $\trans{\sqmat}$ | 転置 | [ペロン–フロベニウスの定理](../statmech/perron-frobenius.qmd) |  |
| $\colvec$ | 一般の列ベクトル | [対称行列のスペクトル分解](../math/symmetric-matrices.qmd) |  |
| $\diagcomp{i}$ | 相似変換に使う対角行列の対角成分 | [詳細つり合い](../statmech/detailed-balance.qmd) |  |
| $\coef{a}$ | 列ベクトルを右固有ベクトルの和に分けたときの係数 | [ペロン–フロベニウスの定理](../statmech/perron-frobenius.qmd) | 番号 a は、固有値の番号と同じ |
| $\idmat$ | 単位行列 | [詳細つり合い](../statmech/detailed-balance.qmd) |  |
| $\objfun$ | 最大・最小にする関数 | [ラグランジュの未定乗数法](../math/lagrange-multipliers.qmd) |  |
| $\confun$ | 条件の関数 | [ラグランジュの未定乗数法](../math/lagrange-multipliers.qmd) | 条件が 2 つ以上あるときは、番号 j を付ける |
| $\conval$ | 条件の値 | [ラグランジュの未定乗数法](../math/lagrange-multipliers.qmd) | 条件が 2 つ以上あるときは、番号 j を付ける |
| $\multiplier$ | 未定乗数 | [ラグランジュの未定乗数法](../math/lagrange-multipliers.qmd) | ラグランジュ関数では、前の符号を負にする |
| $\gradof$ | 勾配（偏微分を縦に並べた列ベクトル） | [ラグランジュの未定乗数法](../math/lagrange-multipliers.qmd) |  |
| $\Lagfun$ | ラグランジュ関数 | [ラグランジュの未定乗数法](../math/lagrange-multipliers.qmd) |  |
