// 対称行列のスペクトル分解のページの触れる部品（道具は _theme/widgets.html、値はセルが #symmetric-data に書く）
// 色の役: 掛ける前の列ベクトルと係数 = sub、掛けた後の列ベクトルと係数 = main
(() => {
  const W = window.Widgets, host = document.getElementById("widget-directions");
  if (!host) return;
  const d = W.data("symmetric-data"), names = ["ψ₁", "ψ₂"], first = [1, 0];
  const row = W.html("div", { class: "w-row" }, host);
  const plane = W.plane(W.panel(row, "列ベクトル（水色が掛ける前、緑が掛けた後）"), { range: 1.95, size: 290, reach: 1.2, lines: d.psi.map((dir, a) => ({ dir, name: names[a] + " の向き" })), name: "掛ける前の矢印", drag: (v) => draw(v) });
  const bars = W.chart(W.panel(row, "右固有ベクトルの係数"), { groups: [], min: -1.8, max: 1.8, height: 250, unit: 56, fit: true });
  const draw = (v) => {
    const after = W.matvec(d.A, v);
    plane.set(v, [{ v, cls: "r-sub", wide: 9, feet: true }, { v: after, cls: "r-main", wide: 3, feet: true }]);
    bars.set(d.psi.map((p, a) => ({ label: `${names[a]} の係数`, items: [{ label: "掛ける前", v: W.dot(p, v), cls: "r-sub" }, { label: "掛けた後", v: W.dot(p, after), cls: "r-main" }] })));
  };
  W.presets(host, [["はじめの矢印に戻す", () => draw(first)]]);
  draw(first);
})();
