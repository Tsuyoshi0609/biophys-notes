// 対称行列のスペクトル分解のページの触れる部品（道具は _theme/widgets.html、値はセルが #symmetric-data に書く）
// 色の役: 行列を掛ける前の x と、その係数 = sub、掛けた後の Ax と、その係数 = main（本文の図と同じ）
(() => {
  const W = window.Widgets, host = document.getElementById("widget-split");
  if (!host) return;
  const d = W.data("symmetric-data"), names = ["ψ₁", "ψ₂"];
  let x = [0.28, 1.96];
  W.html("div", { class: "w-hint" }, host, "輪郭だけの矢印は、長さ 1 の右固有ベクトル ψ₁ と ψ₂。点線の刻みは 0.5。小さい丸は、垂線の足");
  const row = W.html("div", { class: "w-row" }, host);
  const plane = W.plane(W.panel(row, "x の先の白い丸を引く"), {
    size: 360, range: 3, reach: 2, count: false, step: 0.05, grid: 0.5, mesh: false, name: "x",
    lines: d.psi.map((dir, a) => ({ dir, unit: true, name: `${names[a]}（${W.fmt(d.lam[a])} 倍）` })),
    drag: (v) => { x = v; draw(); },
  });
  const bars = W.chart(W.panel(row, "係数（水色は掛ける前、緑は掛けた後）"), { groups: [], min: -3.2, max: 3.2, height: 300, unit: 42, digits: 2, near: true });
  const draw = () => {
    const y = W.matvec(d.A, x);
    plane.set(x, [{ v: x, cls: "r-sub", wide: 11, feet: true, name: "x" }, { v: y, cls: "r-main", wide: 4, feet: true, name: "Ax" }]);
    bars.set(d.psi.map((p, a) => ({
      label: `${names[a]} の係数（${W.fmt(d.lam[a])} 倍）`,
      items: [{ label: "x", v: W.dot(p, x), cls: "r-sub" }, { label: "Ax", v: W.dot(p, y), cls: "r-main" }],
    })));
  };
  draw();
})();
