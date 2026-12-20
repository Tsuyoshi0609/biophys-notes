// 行列のスペクトル分解のページの触れる部品（道具は _theme/widgets.html、値はセルが #eigen-data に書く）
// 色の役: ステップ数とともに変わる量（期待値）= main、ステップ数によらない量（はじめの確率ベクトル、項ごとのはじめの値）= sub
(() => {
  const W = window.Widgets, host = document.getElementById("widget-terms");
  if (!host) return;
  const d = W.data("eigen-data"), N = 20, T = 30;
  const toUnits = (p) => p.map((x) => Math.round(x * N));
  let units = toUnits(d.p0);
  const row = W.html("div", { class: "w-row" }, host);
  const start = W.chart(W.panel(row, "はじめの確率ベクトル（棒を引く）"), { groups: [], max: 1, height: 170, unit: 44, drag: (g, i, v) => { units = W.setShare(units, i, v * N, N); draw(); } });
  const terms = W.chart(W.panel(row, "はじめの、期待値の項（nm）"), { groups: [], min: -3, max: d.obs[0], height: 170, unit: 44, digits: 2 });
  const mark = W.status(host);
  const box = W.panel(host, `距離の期待値（nm）。点線は、項 1 の ${d.obs[0]}`);
  const curve = W.lines(box, { max: 8, ticks: [0, 4, 8], T, every: 5, r: 3.5, xname: "ステップ数", target: d.obs[0], width: Math.min(420, box.clientWidth || 420), height: 230 });
  const draw = () => {
    const p = units.map((u) => u / N);
    const c = d.right.map((v, a) => W.dot(p, v) * d.obs[a]);   // 0 ステップでの項 = (はじめの確率ベクトル・右固有ベクトル) × (左固有ベクトル・距離)
    const gone = Math.abs(W.dot(p, d.right[1])) < 1e-9;          // はじめの確率ベクトルと、2 番の右固有ベクトルの積が 0
    start.set([{ items: d.states.map((s, i) => ({ label: s, v: p[i], cls: "r-sub" })) }]);
    terms.set([{ items: c.map((v, a) => ({ label: `項 ${a + 1}`, v: Math.abs(v) < 1e-9 ? 0 : v, cls: "r-sub" })) }]);
    mark.set([{ ok: gone, text: gone ? "項 2 は 0" : "項 2 は 0 でない" }]);
    const at = (t) => c.reduce((s, v, a) => s + v * d.lam[a] ** t, 0);
    curve.set([{ name: "距離の期待値", values: Array.from({ length: T + 1 }, (_, t) => at(t)), cls: "r-main" }]);
  };
  W.presets(host, [["U 0.3、B 0.3、F 0.4 から始める", () => { units = [6, 6, 8]; draw(); }], ["はじめの値に戻す", () => { units = toUnits(d.p0); draw(); }]]);
  draw();
})();
