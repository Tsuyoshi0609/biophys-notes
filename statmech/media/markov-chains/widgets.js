// マルコフ連鎖のページの触れる部品（道具は _theme/widgets.html、値はセルが #markov-data に書く）
// 色の役: マルコフ連鎖 = main、マルコフ性を満たさない過程 = accent
(() => {
  const W = window.Widgets, d = W.data("markov-data"), P = d.P;

  // 1 つ前の状態ごとの「B から F へ進む確率」を引いて、F にいる確率の時間変化を見る
  const memory = document.getElementById("widget-memory");
  if (memory) {
    const T = 8, p = P[1][2], stay = P[1][1];
    let x = d.fromU, y = d.fromF;
    const run = (a, b) => {
      // 状態を (U, 1 つ前が U の B, 1 つ前が B か時刻 0 の B, 1 つ前が F の B, F) に分けて進める
      const M = [[P[0][0], P[0][1], 0, 0, 0], [1 - stay - a, 0, stay, 0, a], [P[1][0], 0, stay, 0, p], [1 - stay - b, 0, stay, 0, b], [0, 0, 0, P[2][1], P[2][2]]];
      let q = [1, 0, 0, 0, 0];
      const out = [q[4]];
      for (let t = 0; t < T; t++) { q = W.vecmat(q, M); out.push(q[4]); }
      return out;
    };
    const chain = run(p, p);
    const same = (a, b) => Math.abs(a - b) < 1e-9;
    const row = W.html("div", { class: "w-row" }, memory);
    const left = W.panel(row, "いま B の分子が、次に F へ進む確率");
    const right = W.panel(row, "U から始めて、F にいる確率");
    const bars = W.chart(left, { groups: [], max: 1 - stay, height: 170, unit: 64, target: p, digits: 2, drag: (g, i, v) => {
      const u = Math.max(0.05, Math.min(1 - stay, Math.round(v * 20) / 20));
      if (i === 0) x = u; else y = u;
      draw();
    } });
    const graph = W.lines(right, { max: 0.4, ticks: [0, 0.1, 0.2, 0.3, 0.4], T, width: 310, height: 200 });
    W.html("div", { class: "w-hint" }, memory, "棒にかかる点線: 遷移行列の値。1 つ前が B の分子は、この値で F へ進む。棒を動かしても、B に残る確率は同じで、残りが U へ戻る確率になる");
    const mark = W.status(memory);
    const draw = () => {
      const m = run(x, y), k = m.findIndex((v, t) => !same(v, chain[t]));
      bars.set([{ items: [{ label: "1 つ前が U", v: x, cls: same(x, p) ? "r-main" : "r-accent" }, { label: "1 つ前が F", v: y, cls: same(y, p) ? "r-main" : "r-accent" }] }]);
      graph.set([{ name: "マルコフ連鎖", values: chain, cls: "r-main" }, { name: "記憶のある過程", values: m, cls: "r-accent", square: true }]);
      mark.set([same(x, p) && same(y, p) ? { ok: true, text: "マルコフ性を満たす。2 つの折れ線が重なる" } : { ok: false, text: `マルコフ性を満たさない。時刻 ${k} から、2 つの折れ線が離れる` }]);
    };
    W.presets(memory, [["2 本を点線にそろえる", () => { x = p; y = p; draw(); }], ["はじめの値に戻す", () => { x = d.fromU; y = d.fromF; draw(); }]]);
    draw();
  }
})();
