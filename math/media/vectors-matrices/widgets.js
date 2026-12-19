// 「確率ベクトル」のページの触れる部品。道具は _theme/widgets.html、値はページのセルが書く #vm-data。
// 色は役のクラスだけで引く（確率ベクトル = r-main、観測量 = r-sub、一番の結果 = r-accent）
(() => {
  const W = window.Widgets;
  const D = W.data("vm-data");
  const S = D.states;
  const SHADE = ["w-shade-1", "w-shade-2", "w-shade-3"];
  const TOTAL = 20;                 // 確率ベクトルは 0.05 刻み
  const close = (a, b) => Math.abs(a - b) < 1e-9;

  // ---- 確率ベクトルを確率ベクトルのまま写すのは、どの表か ----
  const keep = document.getElementById("keep-prob");
  if (keep) {
    let m = 0;
    let units = [16, 3, 1];
    W.html("div", { class: "w-hint" }, keep, "左の棒を上下に引いて、入れる確率ベクトルを変えます。表を選び替えて、右の棒が 0 より下に沈むか、合計が 1 からはみ出すかを見てください。");
    W.choice(keep, D.tables.map((t) => t.name), (i) => { m = i; update(); });
    const row = W.html("div", { class: "w-row" }, keep);
    const inP = W.panel(row, "入れる確率ベクトル");
    const tab = W.panel(row, "表（行 = 今、列 = 1 ステップ後）");
    const outP = W.panel(row, "出てくるベクトルと、その合計");
    const pv = () => units.map((u) => u / TOTAL);
    const inChart = W.chart(inP, {
      groups: [], min: 0, max: 1, unit: 30,
      drag: (gi, ii, v) => { units = W.setShare(units, ii, v * TOTAL, TOTAL); update(); },
    });
    const table = W.html("table", { class: "w-matrix" }, tab);
    const outChart = W.chart(outP, { groups: [], min: -0.3, max: 1.4, unit: 30, target: 1, targetGroup: 1 });
    const key = W.html("div", { class: "w-hint" }, outP);
    S.forEach((s, i) => {
      W.html("span", { class: "w-key r-main " + SHADE[i] }, key);
      key.appendChild(document.createTextNode(s + " の行から"));
    });
    const st = W.status(keep);
    const update = () => {
      const M = D.tables[m].M, p = pv(), out = W.vecmat(p, M), total = out.reduce((a, b) => a + b, 0);
      inChart.set([{ items: p.map((v, i) => ({ label: S[i], v, cls: "r-main" })) }]);
      table.replaceChildren();
      const head = W.html("tr", {}, table);
      W.html("th", {}, head, "");
      S.forEach((s) => W.html("th", {}, head, s));
      W.html("th", {}, head, "行の和");
      M.forEach((r, i) => {
        const tr = W.html("tr", {}, table);
        W.html("th", {}, tr, S[i]);
        r.forEach((x) => W.html("td", { class: x < 0 ? "w-bad" : "" }, tr, W.fmt(x)));
        const rs = r.reduce((a, b) => a + b, 0);
        W.html("td", { class: close(rs, 1) ? "" : "w-bad" }, tr, W.fmt(rs));
      });
      outChart.set([
        { items: S.map((s, j) => ({ label: s, segs: p.map((pi, i) => ({ v: pi * M[i][j], cls: "r-main " + SHADE[i] })) })) },
        { items: [{ label: "合計", segs: p.map((pi, i) => ({ v: pi * M[i].reduce((a, b) => a + b, 0), cls: "r-main " + SHADE[i] })) }] },
      ]);
      const nonneg = out.every((x) => x > -1e-9), one = close(total, 1);
      st.set([
        { ok: nonneg, text: "出てくる棒が、どれも 0 以上" },
        { ok: one, text: "棒の合計が、ちょうど 1" },
        { ok: nonneg && one, text: nonneg && one ? "確率ベクトルのまま" : "確率ベクトルではなくなった" },
      ]);
    };
    update();
  }

  // ---- 確率ベクトルと観測量が、どの時刻で出会っても期待値は同じ ----
  const two = document.getElementById("two-orders");
  if (two) {
    let units = [TOTAL, 0, 0];
    let f = [0, 0, 1];
    let k = 2;
    W.html("div", { class: "w-hint" }, two, "上の 2 つの棒を引いて、確率ベクトルと観測量を変えます。下の 3 段は、確率ベクトルを先へ進め、観測量を今へ引き戻し、時刻 t で出会わせたものです。");
    const row = W.html("div", { class: "w-row" }, two);
    const pP = W.panel(row, "確率ベクトル p（今）");
    const fP = W.panel(row, "観測量 f（k ステップ後の点）");
    const kP = W.panel(row, "ステップ数 k");
    const pChart = W.chart(pP, {
      groups: [], min: 0, max: 1, unit: 26,
      drag: (gi, ii, v) => { units = W.setShare(units, ii, v * TOTAL, TOTAL); update(); },
    });
    const fChart = W.chart(fP, {
      groups: [], min: 0, max: 1, unit: 26,
      drag: (gi, ii, v) => { f = f.map((x, i) => (i === ii ? Math.max(0, Math.min(1, Math.round(v * 10) / 10)) : x)); update(); },
    });
    W.choice(kP, ["1", "2", "3", "4"], (i) => { k = i + 1; update(); }, 1);
    const unit = 20, gap = 6;
    const rowA = W.panel(two, "確率ベクトルを先に進める: 時刻 t の確率ベクトル");
    const rowB = W.panel(two, "観測量を先に引き戻す: 時刻 t から見た、k ステップ後の点の期待値");
    const rowC = W.panel(two, "時刻 t で出会わせた期待値");
    const aChart = W.chart(rowA, { groups: [], min: 0, max: 1, unit, height: 120 });
    const bChart = W.chart(rowB, { groups: [], min: 0, max: 1, unit, height: 120 });
    const cChart = W.chart(rowC, { groups: [], min: 0, max: 1, unit: 3 * unit + 2 * gap, height: 110, digits: 3 });
    const st = W.status(two);
    const update = () => {
      const p = units.map((u) => u / TOTAL);
      pChart.set([{ items: p.map((v, i) => ({ label: S[i], v, cls: "r-main" })) }]);
      fChart.set([{ items: f.map((v, i) => ({ label: S[i], v, cls: "r-sub" })) }]);
      const dist = [p];
      for (let t = 1; t <= k; t++) dist.push(W.vecmat(dist[t - 1], D.P));
      const back = [f];                       // back[s] = P^s f
      for (let s = 1; s <= k; s++) back.push(W.matvec(D.P, back[s - 1]));
      const ts = [...Array(k + 1).keys()];
      aChart.set(ts.map((t) => ({ label: "t = " + t, items: dist[t].map((v, i) => ({ label: S[i], v, cls: "r-main" })) })));
      bChart.set(ts.map((t) => ({ label: "t = " + t, items: back[k - t].map((v, i) => ({ label: S[i], v, cls: "r-sub" })) })));
      const meet = ts.map((t) => W.dot(dist[t], back[k - t]));
      cChart.set(ts.map((t) => ({ label: "t = " + t, items: [{ v: meet[t], cls: "r-accent" }] })));
      st.set([{ ok: meet.every((x) => close(x, meet[0])), text: "どの時刻で出会わせても、期待値は " + W.fmt(meet[0], 3) }]);
    };
    update();
  }
})();
