// 詳細つり合いのページの図（道具は _theme/widgets.html、値はセルが #balance-data に書く）
// 色の役: 確率ベクトル = sub（1 ステップ後は淡い色）、行き = main、帰り = main の淡い色、確率流 = accent
(() => {
  const W = window.Widgets, d = W.data("balance-data");
  const host = document.getElementById("widget-two-chains");
  if (!host) return;
  const C = [[165, 30], [290, 195], [40, 195]], R = 21, PAIRS = [[0, 1], [1, 2], [2, 0]];
  const unit = (a, b) => { const x = C[b][0] - C[a][0], y = C[b][1] - C[a][1], l = Math.hypot(x, y); return [x / l, y / l]; };
  // 太さ w の矢印。off は進む向きに向かって左へのずれ
  const arrow = (svg, a, b, w, off, cls) => {
    const [ux, uy] = unit(a, b), nx = uy, ny = -ux, g = R + 6, head = 8 + w * 0.6, half = w / 2 + 4;
    const at = (p, t, n) => `${(p[0] + ux * t + nx * (off + n)).toFixed(1)} ${(p[1] + uy * t + ny * (off + n)).toFixed(1)}`;
    W.el("path", { d: `M${at(C[a], g, -w / 2)}L${at(C[b], -g - head, -w / 2)}L${at(C[b], -g - head, -half)}L${at(C[b], -g, 0)}L${at(C[b], -g - head, half)}L${at(C[b], -g - head, w / 2)}L${at(C[a], g, w / 2)}Z`, class: cls }, svg);
  };
  // 矢印の外側（out > 0）か内側に置く数。三角形の中心から見た向きで決める
  const label = (svg, a, b, out, text) => {
    const m = [(C[a][0] + C[b][0]) / 2, (C[a][1] + C[b][1]) / 2], [ux, uy] = unit(a, b), n = [uy, -ux];
    const horizontal = Math.abs(uy) < 0.1;
    W.el("text", { x: m[0] + n[0] * out, y: m[1] + n[1] * out + (horizontal ? 4 : 4), "text-anchor": "middle", class: "w-halo", style: "font-size:13px" }, svg, text);
  };
  const nodes = (svg, names) => names.forEach((s, i) => {
    W.el("circle", { cx: C[i][0], cy: C[i][1], r: R, class: "w-node", style: "stroke-width:2" }, svg);
    W.el("text", { x: C[i][0], y: C[i][1] + 5, "text-anchor": "middle", style: "font-size:15px;font-weight:600" }, svg, s);
  });
  const row = W.html("div", { class: "w-row", style: "justify-content:space-around;gap:1.2rem .6rem" }, host);
  for (const c of d.chains) {
    const p = W.panel(row, c.title), names = c.states, size = { class: "w-fit", width: 330 };
    const note = (t) => W.html("div", { class: "w-hint", style: "margin:.5rem auto .1rem;text-align:center;max-width:330px" }, p, t);
    note("いる確率（濃い棒: 今、薄い棒: 1 ステップ後。数は 2 本とも同じ）");
    const bars = W.el("svg", { ...size, height: 100, viewBox: "0 0 330 100" }, p);
    W.el("line", { x1: 30, x2: 300, y1: 80, y2: 80, class: "w-axis" }, bars);
    names.forEach((s, i) => {
      const x = 75 + 90 * i;
      [c.p0[i], c.p1[i]].forEach((v, k) => W.el("rect", { x: x - 27 + 28 * k, y: 80 - v * 110, width: 26, height: v * 110, class: k ? "r-sub w-shade-3" : "r-sub" }, bars));
      W.el("text", { x, y: 74 - c.p0[i] * 110, "text-anchor": "middle", style: "font-size:13px" }, bars, W.fmt(c.p0[i], 3));
      W.el("text", { x, y: 97, "text-anchor": "middle", style: "font-size:14px;font-weight:600" }, bars, s);
    });
    const full = PAIRS.every(([a, b]) => c.J[a][b] > 0);   // 一回りできるか
    const going = full ? [...names, names[0]].join("→") : PAIRS.filter(([a, b]) => c.J[a][b] > 0).map(([a, b]) => names[a] + "→" + names[b]).join("、");
    const none = (svg) => ["直接の", "行き来なし"].forEach((t, k) => W.el("text", { x: 72, y: 98 + 18 * k, "text-anchor": "middle", class: "w-halo", style: "font-size:13px" }, svg, t));
    note("行き（濃い矢印、" + going + "）と帰り（薄い矢印）の確率。太いほど大きい。とどまる確率は省略");
    const both = W.el("svg", { ...size, height: 232, viewBox: "0 0 330 232" }, p);
    for (const [a, b] of PAIRS) {
      const go = c.J[a][b], back = c.J[b][a];
      if (go === 0 && back === 0) {   // 直接の行き来が無い組
        none(both);
        continue;
      }
      if (go > 0) arrow(both, a, b, go * 90, 9, "r-main");
      if (back > 0) arrow(both, b, a, back * 90, 9, "r-main w-shade-3");
      label(both, a, b, 34, W.fmt(go, 4));
      label(both, b, a, 32, W.fmt(back, 4));
    }
    nodes(both, names);
    note("行きから帰りを引いた差 = 確率流（太さは上と同じ尺度" + (c.balanced ? "、破線は 0）" : "、矢印は差し引きで多い向き）"));
    const net = W.el("svg", { ...size, height: 232, viewBox: "0 0 330 232" }, p);
    for (const [a, b] of PAIRS) {
      const v = c.J[a][b] - c.J[b][a];
      if (c.J[a][b] === 0 && c.J[b][a] === 0) { none(net); continue; }
      if (Math.abs(v) > 1e-9) arrow(net, a, b, v * 90, 0, "r-accent");
      else { const [ux, uy] = unit(a, b); W.el("line", { x1: C[a][0] + ux * 27, y1: C[a][1] + uy * 27, x2: C[b][0] - ux * 27, y2: C[b][1] - uy * 27, class: "w-axis w-dash" }, net); }
      label(net, a, b, 24, W.fmt(v, 4));
    }
    nodes(net, names);
    W.status(p).set([{ ok: true, text: "確率ベクトルは変わらない" }, c.balanced ? { ok: true, text: "行きと帰りが等しい（詳細つり合い）" } : { ok: false, text: "行きと帰りが等しくなく、差し引きで回っている" }]);
  }
})();
