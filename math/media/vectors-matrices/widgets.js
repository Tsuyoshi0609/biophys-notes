// 「確率行列による時間発展」のページの触れる部品。道具は _theme/widgets.html、値はページのセルが書く #vm-data。
// 色の役: 確率 = r-main、距離（最後に足す 3 つの数）= r-sub、期待値 = r-accent（本文の図と同じ割り当て）
(() => {
  const W = window.Widgets;
  const host = document.getElementById("same-length");
  if (!host) return;
  const D = W.data("vm-data");
  const S = D.states;
  const STEP = 20;                  // 確率は 0.05 刻み
  const fmax = Math.max(...D.f);
  const Pf = W.matvec(D.P, D.f);
  let units = D.p.map((x) => Math.round(x * STEP));
  const segs = (v, cls, show) => v.map((x, i) => ({ v: x, cls, label: show ? S[i] + " " + W.fmt(x) : S[i] }));
  const top = W.strips(host, {
    max: 1,
    drag: (k, v) => {               // k 番の境目を動かす。隣の境目は越えない
      const edge = [0];
      for (const u of units) edge.push(edge[edge.length - 1] + u);
      edge[k] = Math.max(edge[k - 1], Math.min(edge[k + 1], Math.round(v * STEP)));
      units = units.map((_, i) => edge[i + 1] - edge[i]);
      update();
    },
  });
  const low = W.strips(host, { max: fmax, end: (x) => W.fmt(x) + " nm" });
  const st = W.status(host);
  const update = () => {
    const p = units.map((u) => u / STEP), p1 = W.vecmat(p, D.P);
    const a = p1.map((x, j) => x * D.f[j]), b = p.map((x, i) => x * Pf[i]);
    top.set([{ title: "いまの確率", segs: segs(p, "r-main", true) }]);
    low.set([
      { title: "確率を先に求める計算（区切りは、1 ステップ後の状態）", segs: segs(a, "r-sub") },
      { title: "期待値を先に求める計算（区切りは、いまの状態）", segs: segs(b, "r-sub") },
    ]);
    const sum = (v) => v.reduce((x, y) => x + y, 0);
    st.set([{ ok: Math.abs(sum(a) - sum(b)) < 1e-9, text: "2 本の長さは同じ（" + W.fmt(sum(a), 3) + " nm）" }]);
  };
  update();
})();
