// ラグランジュの未定乗数法のページの触れる部品（道具は _theme/widgets.html、値はセルが #lagrange-data に書く）
// 色の役: 条件の曲線と ∇g = sub、f の等高線・∇f・最大値 = main（本文の図と同じ）、∇f の曲線に沿った成分・見積もりとのずれ = accent
(() => {
  const W = window.Widgets;
  if (!document.getElementById("lagrange-data")) return;
  const d = W.data("lagrange-data"), [a1, a2] = d.a;
  const f = (x) => a1 * x[0] + a2 * x[1];
  const css = (role, w, dash) => `stroke: var(--c-${role}); stroke-width: ${w}; fill: none` + (dash ? `; stroke-dasharray: ${dash}` : "");

  // 矢印（線と頭）。role は色の変数の名前（main-strong など）
  const arrow = (svg, p, q, role, w) => {
    const L = Math.hypot(q[0] - p[0], q[1] - p[1]);
    if (L < 3) return;
    const e = [(q[0] - p[0]) / L, (q[1] - p[1]) / L], h = Math.min(11, L * 0.6), b = [q[0] - e[0] * h, q[1] - e[1] * h];
    W.el("line", { x1: p[0], y1: p[1], x2: b[0], y2: b[1], style: css(role, w) }, svg);
    W.el("path", { d: `M${q}L${b[0] - e[1] * h * 0.5},${b[1] + e[0] * h * 0.5}L${b[0] + e[1] * h * 0.5},${b[1] - e[0] * h * 0.5}Z`, style: `fill: var(--c-${role})` }, svg);
  };
  const poly = (svg, pts, role, w, dash) => W.el("polyline", { points: pts.map((p) => p.join(",")).join(" "), style: css(role, w, dash) }, svg);
  const line = (svg, p, q, role, w, dash) => W.el("line", { x1: p[0], y1: p[1], x2: q[0], y2: q[1], style: css(role, w, dash) }, svg);
  const dot = (svg, p, role, r) => W.el("circle", { cx: p[0], cy: p[1], r, style: `fill: var(--c-${role})` }, svg);
  const label = (svg, x, y, s, at = {}) => W.el("text", { x, y, class: "w-halo", style: "font-size: 13px", ...at }, svg, s);
  const range = (lo, hi, n) => Array.from({ length: n + 1 }, (_, i) => lo + ((hi - lo) * i) / n);
  const box = (host, w, h, name) => W.el("svg", { class: "w-fit", width: w, height: h, viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": name }, host);

  // 引ける点。at(ev) は絵の座標。set は引いた位置か、キーで変えた値を受ける
  const handle = (svg, name, get, set, step) => {
    const g = W.el("g", { tabindex: 0, role: "slider", "aria-label": name, class: "w-grab", style: "cursor: move" }, svg);
    W.el("circle", { r: 22, class: "w-hit" }, g);
    W.el("circle", { r: 10, class: "w-node w-move" }, g);
    const at = (ev) => { const r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal; return [((ev.clientX - r.left) / r.width) * vb.width, ((ev.clientY - r.top) / r.height) * vb.height]; };
    let on = false;
    g.addEventListener("pointerdown", (ev) => { on = true; g.setPointerCapture(ev.pointerId); ev.preventDefault(); });
    g.addEventListener("pointermove", (ev) => { if (on) set(null, at(ev)); });
    for (const n of ["pointerup", "pointercancel"]) g.addEventListener(n, () => { on = false; });
    g.addEventListener("keydown", (ev) => {
      const k = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[ev.key];
      if (k) { ev.preventDefault(); set(get() + k * step, null); }
    });
    return (p) => { g.setAttribute("transform", `translate(${p[0]},${p[1]})`); svg.appendChild(g); };
  };

  // 部品 1: 条件の曲線の上の点を動かし、∇f の曲線に沿った成分と、曲線に沿った f の値の頂上を見比べる
  const along = document.getElementById("widget-along");
  if (along) {
    const r0 = Math.sqrt(d.b0), S = 44, ox = 28, oy = 300, m = (x) => [ox + S * x[0], oy - S * x[1]];
    W.html("div", { class: "w-hint" }, along, "左: 緑の破線は、点を通る f の等高線。矢印の長さは、どれも実際の 0.2 倍。右: 横軸は、点 (5, 0) から条件の曲線に沿って左回りに測った長さ。黄色の線分は、点での接線で、その傾きは符号つきの数 ∇fᵀu");
    const row = W.html("div", { class: "w-row" }, along);
    const left = box(W.panel(row, "点の位置と勾配（白い丸を引く）"), 320, 320, "条件の曲線の上の点と、勾配の矢印");
    const right = box(W.panel(row, "条件の曲線に沿った f の値"), 320, 320, "条件の曲線に沿った f の値のグラフ");
    const mark = W.status(along);
    const T = (r0 * Math.PI) / 2, sA = r0 * Math.atan2(d.A[1], d.A[0]);
    const gx = (s) => 40 + s * 34, gy = (v) => 282 - (v - 14) * 21;
    let pos = r0 * Math.atan2(d.P[1], d.P[0]);
    const put = handle(left, "条件の曲線の上の点", () => pos, (v, xy) => {
      if (xy) v = r0 * Math.atan2(Math.max(0, oy - xy[1]), Math.max(1e-6, xy[0] - ox));
      pos = Math.min(T - 0.12, Math.max(0.12, v));
      if (Math.abs(pos - sA) < (xy ? 0.1 : 0.05)) pos = sA;
      draw();
    }, 0.1);
    const draw = () => {
      left.replaceChildren();
      right.replaceChildren();
      line(left, m([0, 0]), m([6.6, 0]), "muted", 1);
      line(left, m([0, 0]), m([0, 6.6]), "muted", 1);
      label(left, m([6.5, 0])[0], oy + 16, "x₁", { class: "w-muted" });
      label(left, 6, m([0, 6.4])[1], "x₂", { class: "w-muted" });
      poly(left, range(0, Math.PI / 2, 60).map((t) => m([r0 * Math.cos(t), r0 * Math.sin(t)])), "sub-strong", 3.2);
      const t = pos / r0, p = [r0 * Math.cos(t), r0 * Math.sin(t)], u = [-Math.sin(t), Math.cos(t)];
      const k = a1 * u[0] + a2 * u[1], v = f(p), top = Math.abs(k) < 0.02;
      // p を通る f の等高線（a1 x1 + a2 x2 = v）
      line(left, m([0, v / a2]), m([v / a1, 0]), "main-strong", 1.3, "6 4");
      const q = m(p), sc = 0.2;
      arrow(left, q, m([p[0] + sc * 2 * p[0], p[1] + sc * 2 * p[1]]), "sub-strong", 4);
      arrow(left, q, m([p[0] + sc * a1, p[1] + sc * a2]), "main-strong", 3);
      if (!top) arrow(left, q, m([p[0] + sc * k * u[0], p[1] + sc * k * u[1]]), "accent-strong", 3.4);
      const eg = m([p[0] * 1.42, p[1] * 1.42]);
      label(left, eg[0] + 6, eg[1] - 4, "∇g");
      const ef = m([p[0] + sc * a1, p[1] + sc * a2]);
      label(left, ef[0] - 6, ef[1] - 6, "∇f", { "text-anchor": "end" });
      put(q);
      // 右: 曲線に沿った f の値
      line(right, [40, 282], [314, 282], "muted", 1);
      line(right, [40, 282], [40, 30], "muted", 1);
      for (const w of [15, 20, 25]) label(right, 34, gy(w) + 4, String(w), { "text-anchor": "end", class: "w-muted" });
      label(right, 312, 304, "曲線に沿った長さ", { "text-anchor": "end", class: "w-muted" });
      label(right, 10, 22, "f の値");
      poly(right, range(0, T, 80).map((s) => [gx(s), gy(f([r0 * Math.cos(s / r0), r0 * Math.sin(s / r0)]))]), "main-strong", 2.6);
      const w = 1.1, at = (e) => [gx(pos + e), gy(v + k * e)];
      line(right, at(-w), at(w), top ? "text" : "accent-strong", 2.6);
      line(right, [gx(pos), gy(v) + 8], [gx(pos), 282], "muted", 1, "3 4");
      dot(right, [gx(pos), gy(v)], "text", 5);
      label(right, gx(pos), gy(v) - 14, `f = ${W.fmt(v, 1)}`, { "text-anchor": "middle" });
      mark.set([top
        ? { ok: true, text: "∇f の、曲線に沿った成分は 0。∇f は ∇g の定数倍で、f は頂上" }
        : { ok: false, text: `∇f の、曲線に沿った成分が残る（黄色の矢印）。その向きに動くと f が増える` }]);
    };
    draw();
  }

  // 部品 2: 最大の点を引いて条件の値 b を変え、見積もり 25 + μ(b − 25) と解き直した最大値を見比べる
  const shift = document.getElementById("widget-shift");
  if (shift) {
    const S = 27, ox = 24, oy = 296, m = (x) => [ox + S * x[0], oy - S * x[1]], c = [a1 / Math.hypot(a1, a2), a2 / Math.hypot(a1, a2)];
    const best = (b) => Math.hypot(a1, a2) * Math.sqrt(b), est = (b) => best(d.b0) + d.mu * (b - d.b0);
    W.html("div", { class: "w-hint" }, shift, `左: 白い丸は、原点からの点線の上を動く。緑の線分は、最大の点で条件の曲線に接する f の等高線。右: 破線は、傾き μ = ${W.fmt(d.mu)} の見積もり ${W.fmt(best(d.b0))} + ${W.fmt(d.mu)} × (b − ${d.b0})。緑の曲線は、解き直した最大値。黒い点は b = ${d.b0}`);
    const row = W.html("div", { class: "w-row" }, shift);
    const left = box(W.panel(row, "条件の曲線と最大の点（白い丸を引く）"), 320, 320, "条件の値を変えたときの、条件の曲線と最大の点");
    const right = box(W.panel(row, "条件の値 b と最大値"), 320, 320, "条件の値と最大値のグラフ");
    const mark = W.html("div", { class: "w-hint" }, shift);
    const gx = (b) => 40 + b * 2.7, gy = (v) => 282 - v * 4;
    let b = 64;
    const put = handle(left, "条件の値", () => b, (v, xy) => {
      if (xy) { const r = Math.max(0, ((xy[0] - ox) * c[0] + (oy - xy[1]) * c[1]) / S); v = r * r; }
      b = Math.min(100, Math.max(4, Math.round(v)));
      if (Math.abs(b - d.b0) < 1.5 && xy) b = d.b0;
      draw();
    }, 1);
    const arc = (r) => range(0, Math.PI / 2, 50).map((t) => m([r * Math.cos(t), r * Math.sin(t)]));
    const draw = () => {
      left.replaceChildren();
      right.replaceChildren();
      line(left, m([0, 0]), m([10.8, 0]), "muted", 1);
      line(left, m([0, 0]), m([0, 10.6]), "muted", 1);
      line(left, m([0, 0]), m([10.4 * c[0], 10.4 * c[1]]), "muted", 1, "2 4");
      poly(left, arc(Math.sqrt(d.b0)), "sub", 1.6);
      label(left, m([Math.sqrt(d.b0), 0])[0], oy + 16, `半径 √${d.b0}`, { "text-anchor": "middle", class: "w-muted" });
      const r = Math.sqrt(b), p = [c[0] * r, c[1] * r], q = m(p), e = [-c[1] * 2.6, c[0] * 2.6];
      poly(left, arc(r), "sub-strong", 3.2);
      line(left, m([p[0] + e[0], p[1] + e[1]]), m([p[0] - e[0], p[1] - e[1]]), "main-strong", 2.4);
      label(left, q[0] + 14, q[1] - 8, `最大値 ${W.fmt(best(b), 2)}`);
      label(left, m([r, 0])[0], oy + 16, `半径 √${b}`, { "text-anchor": "middle" });
      put(q);
      // 右: 条件の値と最大値
      line(right, [40, 282], [314, 282], "muted", 1);
      line(right, [40, 282], [40, 24], "muted", 1);
      for (const w of [20, 40, 60]) label(right, 34, gy(w) + 4, String(w), { "text-anchor": "end", class: "w-muted" });
      for (const w of [0, 25, 50, 100]) label(right, gx(w), 300, String(w), { "text-anchor": "middle", class: "w-muted" });
      label(right, 312, 316, "条件の値 b", { "text-anchor": "end", class: "w-muted" });
      label(right, 10, 18, "最大値");
      line(right, [gx(0), gy(est(0))], [gx(100), gy(est(100))], "text", 1.6, "6 4");
      poly(right, range(0, 100, 120).map((x) => [gx(x), gy(best(x))]), "main-strong", 2.6);
      dot(right, [gx(d.b0), gy(best(d.b0))], "text", 4);
      const gap = est(b) - best(b);
      if (Math.abs(gy(est(b)) - gy(best(b))) > 1) line(right, [gx(b), gy(best(b))], [gx(b), gy(est(b))], "accent-strong", 4);
      dot(right, [gx(b), gy(best(b))], "main-strong", 5.5);
      mark.textContent = `b = ${b}: 見積もり ${W.fmt(est(b), 2)}、解き直した最大値 ${W.fmt(best(b), 2)}、ずれ（黄色の線）${W.fmt(gap, 2)}`;
    };
    draw();
  }
})();
