// 「マルコフ連鎖」のページの触れる部品。道具は _theme/widgets.html、値はページのセルが書く #mc-data。
// 色は役のクラスだけで引く（経路・確率ベクトル・マルコフ連鎖 = r-main、確率 0 の矢印と、1 つ前の状態にも依る過程 = r-accent）
(() => {
  const W = window.Widgets;
  const D = W.data("mc-data");
  const S = D.states, P = D.P, Q = D.Q;      // Q[h] は、1 つ前の状態が h のときの、B の行
  const B = S.indexOf("B"), F = S.indexOf("F");

  // ---- 経路の点を動かすと、確率が矢印ごとに何倍になるか ----
  const path = document.getElementById("path-prob");
  if (path) {
    const size = { unit: 36, groupGap: 72 };
    const grid = W.panel(path, "");
    const bars = W.panel(path, "その時刻までの経路の確率");
    const chart = W.chart(bars, { groups: [], min: 0, max: 1, height: 130, digits: 4, fit: true, ...size });
    const st = W.status(path);
    const update = (sel) => {
      const prob = [1];
      for (let t = 1; t < sel.length; t++) prob.push(prob[t - 1] * P[sel[t - 1]][sel[t]]);
      chart.set(prob.map((v, t) => ({ items: [{ label: S[sel[t]], v, cls: "r-main" }] })));
      const total = prob[prob.length - 1];
      st.set([total > 0
        ? { ok: true, text: "経路 " + sel.map((i) => S[i]).join(" → ") + " の確率は " + W.fmt(total, 4) }
        : { ok: false, text: "U と F の間を直接移る確率は 0 なので、経路の確率も 0" }]);
    };
    const l = W.lattice(grid, { states: S, sel: D.path, fixed: [0], weight: (i, j) => P[i][j], on: update, ...size });
    W.presets(path, [["始めの経路に戻す", () => { l.set(D.path); update(D.path); }]]);
    update(D.path);
  }

  // ---- 初期分布を変えると、B から F へ移る条件つき確率が動くか ----
  const start = document.getElementById("start-dist");
  if (start) {
    const TOTAL = 40, T = 8;                 // 初期分布は 0.025 刻み
    let units = [TOTAL, 0, 0];
    // 時刻 t に B にいる鎖が、次に F へ移る確率。row(h, i) は、1 つ前が h で今が i の鎖の行。B にいる鎖が無い時刻は null
    const toF = (p0, row) => {
      const out = [p0[B] > 0 ? P[B][F] : null];
      let w = P.map((r, h) => r.map((x) => p0[h] * x));      // w[h][i] = 1 つ前が h で、今が i の確率
      for (let t = 1; t <= T; t++) {
        const b = w.reduce((a, r) => a + r[B], 0);
        out.push(b > 1e-12 ? w.reduce((a, r, h) => a + r[B] * row(h, B)[F], 0) / b : null);
        w = S.map((_, i) => S.map((_, j) => w.reduce((a, r, h) => a + r[i] * row(h, i)[j], 0)));
      }
      return out;
    };
    const box = W.html("div", { class: "w-row" }, start);
    const left = W.panel(box, "初期分布（棒を上下に引く）");
    const right = W.panel(box, "B にいる鎖が、次の時刻に F にいる確率");
    const chart = W.chart(left, {
      groups: [], min: 0, max: 1, unit: 34, digits: 3,
      drag: (gi, ii, v) => { units = W.setShare(units, ii, v * TOTAL, TOTAL); update(); },
    });
    const graph = W.lines(right, { max: 0.6, ticks: [0, 0.2, 0.4, 0.6], T, width: 400, height: 210 });
    const st = W.status(start);
    const set = (p) => () => { units = p.map((x) => Math.round(x * TOTAL)); update(); };
    W.presets(start, [["時刻 0 に全部 U", set([1, 0, 0])], ["時刻 0 に全部 F", set([0, 0, 1])], ["本文の例の初期分布", set(D.start)]]);
    const update = () => {
      const p0 = units.map((u) => u / TOTAL);
      chart.set([{ items: p0.map((v, i) => ({ label: S[i], v, cls: "r-main" })) }]);
      const plain = toF(p0, (h, i) => P[i]), memory = toF(p0, (h, i) => (i === B ? Q[h] : P[i]));
      graph.set([
        { name: "マルコフ連鎖", values: plain, cls: "r-main" },
        { name: "1 つ前の状態にも依る過程", values: memory, cls: "r-accent", square: true },
      ]);
      const same = (v) => v.every((x) => x === null || Math.abs(x - P[B][F]) < 1e-9);
      const seen = memory.filter((x) => x !== null), low = W.fmt(Math.min(...seen), 3), high = W.fmt(Math.max(...seen), 3);
      const range = low === high ? low : low + "〜" + high;      // 線が重なって見えるときも、ずれが読めるように
      st.set([
        { ok: same(plain), text: "マルコフ連鎖: どの時刻でも " + W.fmt(P[B][F]) },
        { ok: same(memory), text: "1 つ前の状態にも依る過程: " + (same(memory) ? "この初期分布では、どの時刻でも " + W.fmt(P[B][F]) + " で、マルコフ連鎖と等しい" : range + " で、" + W.fmt(P[B][F]) + " でない時刻がある") },
      ]);
    };
    update();
  }
})();
