// マルコフ連鎖のページの触れる部品（道具は _theme/widgets.html、値はセルが #markov-data に書く）
// 色の役: 経路とその確率・マルコフ連鎖 = main、マルコフ性を満たさない過程 = accent
(() => {
  const W = window.Widgets, d = W.data("markov-data"), P = d.P, S = d.states;

  // 経路を引いて、その時刻までの経路の確率を棒で見る
  const path = document.getElementById("widget-path");
  if (path) {
    const size = { unit: 40, groupGap: 26 };
    const draw = (sel) => {
      const v = [1];
      for (let t = 1; t < sel.length; t++) v.push(v[t - 1] * P[sel[t - 1]][sel[t]]);
      bars.set(v.map((x) => ({ items: [{ v: x, cls: "r-main" }] })));
      mark.set([v[v.length - 1] > 0 ? { ok: true, text: "起こりうる経路" } : { ok: false, text: "起こらない経路。遷移確率が 0 の矢印から先は、確率も 0" }]);
    };
    const first = d.path;
    const grid = W.lattice(path, { states: S, sel: first, fixed: [0], weight: (i, j) => P[i][j], ...size, on: draw });
    W.html("div", { class: "w-hint" }, path, "棒: その時刻までの経路の確率");
    const bars = W.chart(path, { groups: [], max: 1, height: 130, digits: 4, fit: true, ...size });
    const mark = W.status(path);
    draw(first);
    void grid;
  }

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
    W.html("div", { class: "w-hint" }, left, "点線: 遷移行列の値。1 つ前が B なら、この値");
    const graph = W.lines(right, { max: 0.4, ticks: [0, 0.1, 0.2, 0.3, 0.4], T, width: 310, height: 200 });
    const mark = W.status(memory);
    const draw = () => {
      const m = run(x, y), k = m.findIndex((v, t) => !same(v, chain[t]));
      bars.set([{ items: [{ label: "1 つ前が U", v: x, cls: same(x, p) ? "r-main" : "r-accent" }, { label: "1 つ前が F", v: y, cls: same(y, p) ? "r-main" : "r-accent" }] }]);
      graph.set([{ name: "マルコフ連鎖", values: chain, cls: "r-main" }, { name: "棒のとおりに移る過程", values: m, cls: "r-accent", square: true }]);
      mark.set([same(x, p) && same(y, p) ? { ok: true, text: "マルコフ性を満たす。2 つの線が重なる" } : { ok: false, text: `マルコフ性を満たさない。時刻 ${k} から、2 つの線が離れる` }]);
    };
    W.presets(memory, [["2 本を点線にそろえる", () => { x = p; y = p; draw(); }], ["はじめの値に戻す", () => { x = d.fromU; y = d.fromF; draw(); }]]);
    draw();
  }
})();
