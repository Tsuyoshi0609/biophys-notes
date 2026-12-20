// 2 つの時刻の同時分布のページの触れる部品（道具は _theme/widgets.html、値はセルが #joint-data に書く）
// 色の役: 周辺分布（動かない 2 本の棒）= sub、組の確率（帯）= main、U から F への組 = accent
(() => {
  const W = window.Widgets, d = W.data("joint-data"), J = d.J, [U, B, F] = [0, 1, 2];
  const host = document.getElementById("widget-coupling");
  if (!host) return;
  const low = Math.max(0, J[U][F] - J[B][U]), high = J[U][F] + Math.min(J[B][F], J[U][U]);
  let x = J[U][F];
  const row = W.html("div", { class: "w-row" }, host);
  const left = W.panel(row, "U から F への組の確率"), right = W.panel(row, "2 つの時刻の間の移り方");
  const bar = W.chart(left, { groups: [], max: high, height: 150, unit: 64, digits: 2, drag: (g, i, v) => { x = Math.max(low, Math.min(high, Math.round(v * 100) / 100)); draw(); } });
  const picture = W.ribbons(right, { states: d.states, titles: ["はじめ", "2 ステップ後"] });
  const mark = W.status(host);
  const sums = (M) => [M.map((r) => r.reduce((a, b) => a + b, 0)), M[0].map((_, j) => M.reduce((a, r) => a + r[j], 0))];
  const same = (a, b) => a.every((v, i) => Math.abs(v - b[i]) < 1e-9);
  const [start, end] = sums(J);
  const draw = () => {
    const e = x - J[U][F], M = J.map((r) => r.slice());
    M[U][F] += e; M[U][U] -= e; M[B][U] += e; M[B][F] -= e;
    const [a, b] = sums(M);
    bar.set([{ items: [{ label: "U → F", v: x, cls: "r-accent" }] }]);
    picture.set(M.map((r) => r.map((v) => Math.max(0, v))), (i, j) => (i === U && j === F ? "r-accent" : "r-main"));
    mark.set([{ ok: same(a, start), text: "はじめの確率ベクトルは変わらない" }, { ok: same(b, end), text: "2 ステップ後の確率ベクトルは変わらない" }]);
  };
  W.presets(host, [["遷移行列から求めた値に戻す", () => { x = J[U][F]; draw(); }]]);
  draw();
})();
