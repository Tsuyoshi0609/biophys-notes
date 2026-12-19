// 「確率ベクトル」のページの触れる部品。道具は _theme/widgets.html、値はページのセルが書く #vm-data。
// 色は役のクラスだけで引く（確率ベクトル = r-main、観測量 = r-sub、一番の結果 = r-accent）
(() => {
  const W = window.Widgets;
  const D = W.data("vm-data");
  const S = D.states;
  const TOTAL = 20;                 // 確率ベクトルは 0.05 刻み
  const close = (a, b) => Math.abs(a - b) < 1e-9;

  // ---- 掛けた結果が確率ベクトルになるのは、どの行列か ----
  const keep = document.getElementById("keep-prob");
  if (keep) {
    let m = 0;
    let units = [16, 3, 1];
    W.choice(keep, D.tables.map((t) => t.name), (i) => { m = i; update(); });
    const row = W.html("div", { class: "w-row" }, keep);
    const inP = W.panel(row, "確率ベクトル p");
    const tab = W.panel(row, "行列 M（行 = いま、列 = 1 ステップ後）");
    const outP = W.panel(row, "掛けた結果 pM と、その和");
    const pv = () => units.map((u) => u / TOTAL);
    const inChart = W.chart(inP, {
      groups: [], min: 0, max: 1, unit: 30,
      drag: (gi, ii, v) => { units = W.setShare(units, ii, v * TOTAL, TOTAL); update(); },
    });
    const table = W.html("table", { class: "w-matrix" }, tab);
    const outChart = W.chart(outP, { groups: [], min: -0.3, max: 1.5, unit: 34, target: 1, targetGroup: 1, digits: 3 });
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
        { items: S.map((s, j) => ({ label: s, v: out[j], cls: "r-main" })) },
        { items: [{ label: "和", v: total, cls: "r-main" }] },
      ]);
      const nonneg = out.every((x) => x > -1e-9), one = close(total, 1);
      st.set([
        { ok: nonneg, text: "結果に、負の数が無い" },
        { ok: one, text: "結果の和が 1" },
        { ok: nonneg && one, text: "結果が確率ベクトル" },
      ]);
    };
    update();
  }

  // ---- 確率ベクトルと観測量を、どの時刻で掛けても期待値は同じ ----
  const two = document.getElementById("two-orders");
  if (two) {
    let units = [0, TOTAL, 0];     // 最初の問い（全部 U）では期待値が小さく、棒の高さを見比べにくい
    let f = [0, 0, 1];
    let k = 2;
    const row = W.html("div", { class: "w-row" }, two);
    const pP = W.panel(row, "時刻 0 の確率ベクトル");
    const fP = W.panel(row, "時刻 k の観測量");
    const kP = W.panel(row, "値を調べる時刻 k");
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
    const rowA = W.panel(two, "時刻 t の確率ベクトル");
    const rowB = W.panel(two, "時刻 t へ引き戻した観測量");
    const rowC = W.panel(two, "時刻 t で 2 つを掛けて足した期待値");
    const aChart = W.chart(rowA, { groups: [], min: 0, max: 1, unit, height: 120 });
    const bChart = W.chart(rowB, { groups: [], min: 0, max: 1, unit, height: 120 });
    const cChart = W.chart(rowC, { groups: [], min: 0, max: 1, unit: 3 * unit + 2 * gap, height: 110, digits: 3 });
    W.html("div", { class: "w-hint" }, two, "数は丸めて示しています（割合と観測量は小数第 2 位まで、期待値は第 3 位まで）");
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
      const meet = ts.map((t) => Math.round(W.dot(dist[t], back[k - t]) * 1e9) / 1e9);   // 四捨五入の境目で、計算の順による誤差を数に出さない
      cChart.set(ts.map((t) => ({ label: "t = " + t, items: [{ v: meet[t], cls: "r-accent" }] })));
      st.set([{ ok: meet.every((x) => close(x, meet[0])), text: "どの時刻 t で掛けても、期待値は " + W.fmt(meet[0], 3) }]);
    };
    update();
  }
})();
