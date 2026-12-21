// ラグランジュの未定乗数法のページの触れる部品（道具は _theme/widgets.html、値はセルが #lagrange-data に書く）
// 色の役: 条件の線と ∇g = sub、等高線・∇f・最大値 = main、残り r = accent、接線 = text（本文の図と同じ）
(() => {
  const W = window.Widgets, el = W.el;
  const A = document.getElementById("widget-residual"), B = document.getElementById("widget-value");
  if (!A || !B) return;
  const { a, q, b: b0, shrink: K } = W.data("lagrange-data");              // f = a1 x1 + a2 x2 − q1 x1² − q2 x2²
  const f = (x, y) => a[0] * x + a[1] * y - q[0] * x * x - q[1] * y * y;
  const grad = (x, y) => [a[0] - 2 * q[0] * x, a[1] - 2 * q[1] * y];
  const top = [a[0] / (2 * q[0]), a[1] / (2 * q[1])], fmax = f(...top);
  const best = (b) => { const m = (a[0] / (2 * q[0]) + a[1] / (2 * q[1]) - b) / (1 / (2 * q[0]) + 1 / (2 * q[1])); return { m, x: [(a[0] - m) / (2 * q[0]), (a[1] - m) / (2 * q[1])] }; };
  const C = (r) => `var(--c-${r})`;
  const minus = (v, d = 1) => W.fmt(v, d).replace("-", "−");

  // 目盛りの付いた枠。box = [x0, x1, y0, y1]
  let uid = 0;
  const frame = (host, box, w, h, xt, yt, xn, yn, grab) => {
    const L = 30, R = 8, T = 22, D = 34, [x0, x1, y0, y1] = box;
    const X = (x) => L + ((x - x0) / (x1 - x0)) * (w - L - R), Y = (y) => h - D - ((y - y0) / (y1 - y0)) * (h - T - D);
    const svg = el("svg", { class: "w-fit" + (grab ? " w-grab" : ""), width: w, height: h, viewBox: `0 0 ${w} ${h}` }, host);
    const id = "lagrange-clip-" + uid++;
    let g;
    const v = {
      svg, X, Y,
      clear() {
        svg.replaceChildren();
        el("rect", { x: L, y: T, width: w - L - R, height: h - T - D }, el("clipPath", { id }, el("defs", {}, svg)));
        for (const t of xt) el("text", { x: X(t), y: h - D + 15, "text-anchor": "middle", class: "w-muted" }, svg, W.fmt(t));
        for (const t of yt) el("text", { x: L - 5, y: Y(t) + 4, "text-anchor": "end", class: "w-muted" }, svg, W.fmt(t));
        el("path", { d: `M${L} ${T}V${h - D}H${w - R}`, fill: "none", style: `stroke: ${C("muted")}` }, svg);
        el("text", { x: w - R, y: h - 4, "text-anchor": "end" }, svg, xn);
        el("text", { x: 2, y: 12 }, svg, yn);
        g = el("g", { "clip-path": `url(#${id})` }, svg);
      },
      line(p, r, col, wd, dash) { el("line", { x1: X(p[0]), y1: Y(p[1]), x2: X(r[0]), y2: Y(r[1]), style: `stroke: ${C(col)}; stroke-width: ${wd}` + (dash ? "; stroke-dasharray: 6 4" : "") }, g); },
      curve(fn, s0, s1, col, wd) { const d = Array.from({ length: 81 }, (_, i) => { const s = s0 + ((s1 - s0) * i) / 80; return `${X(s)} ${Y(fn(s))}`; }); el("path", { d: "M" + d.join("L"), fill: "none", style: `stroke: ${C(col)}; stroke-width: ${wd}` }, g); },
      contour(k, wd) {
        if (k >= fmax) return;
        el("ellipse", { cx: X(top[0]), cy: Y(top[1]), rx: X(Math.sqrt((fmax - k) / q[0])) - X(0), ry: Y(0) - Y(Math.sqrt((fmax - k) / q[1])), fill: "none", style: `stroke: ${C("main-strong")}; stroke-width: ${wd}` }, g);
      },
      arrow(p, d, role, wd) {
        const x = X(p[0]), y = Y(p[1]), dx = X(p[0] + d[0]) - x, dy = Y(p[1] + d[1]) - y, n = Math.hypot(dx, dy);
        if (n < 2) return;
        const e = [dx / n, dy / n], hd = Math.min(n, wd + 9), w2 = wd / 2, at = (t, s) => `${x + e[0] * t - e[1] * s} ${y + e[1] * t + e[0] * s}`;
        el("path", { d: `M${at(0, w2)}L${at(n - hd, w2)}L${at(n - hd, w2 + 4)}L${at(n, 0)}L${at(n - hd, -w2 - 4)}L${at(n - hd, -w2)}L${at(0, -w2)}Z`, style: `fill: ${C(role)}; stroke: ${C(role + "-strong")}` }, g);
      },
      ring(p) { el("circle", { cx: X(p[0]), cy: Y(p[1]), r: 6, style: `fill: ${C("back")}; stroke: ${C("text")}; stroke-width: 1.5` }, g); },
      text(p, s, dx = 0, dy = 0, anchor = "start") { el("text", { x: X(p[0]) + dx, y: Y(p[1]) + dy, "text-anchor": anchor, class: "w-halo", style: "font-size: 14px" }, svg, s); },
    };
    return v;
  };

  // 白い丸を引くか、矢印キーで動かす
  const handle = (v, p, name, now, move, step) => {
    const c = el("circle", { cx: v.X(p[0]), cy: v.Y(p[1]), r: 9, class: "w-node w-move", tabindex: 0, role: "slider", "aria-label": name, "aria-valuenow": now }, v.svg);
    c.addEventListener("keydown", (ev) => { const s = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[ev.key]; if (s) { ev.preventDefault(); move(now + s * step, true); } });
    return c;
  };
  const grab = (v, near, on) => {
    let act = false;
    const at = (ev) => { const r = v.svg.getBoundingClientRect(), s = v.svg.viewBox.baseVal; return [((ev.clientX - r.left) / r.width) * s.width, ((ev.clientY - r.top) / r.height) * s.height]; };
    const inv = ([px, py]) => [(px - v.X(0)) / (v.X(1) - v.X(0)), (py - v.Y(0)) / (v.Y(1) - v.Y(0))];
    v.svg.addEventListener("pointerdown", (ev) => { const p = at(ev), c = near(); if (Math.hypot(p[0] - v.X(c[0]), p[1] - v.Y(c[1])) > 30) return; act = true; v.svg.setPointerCapture(ev.pointerId); ev.preventDefault(); });
    v.svg.addEventListener("pointermove", (ev) => { if (act) on(inv(at(ev))); });
    for (const k of ["pointerup", "pointercancel"]) v.svg.addEventListener(k, () => { act = false; });
  };
  const box = [-0.4, 5.4, -0.5, 3.9], ticks = [[0, 1, 2, 3, 4, 5], [0, 1, 2, 3]];

  // 残り r を 0 にする
  {
    const row = W.html("div", { class: "w-row" }, A);
    const v = frame(W.panel(row, "白い丸を、条件の線に沿って動かす"), box, 390, 310, ...ticks, "x₁", "x₂", true);
    const h = frame(W.panel(row, "条件の線の上での f の値"), [-0.2, 3.5, 0, 21], 300, 310, [0, 1, 2, 3], [0, 5, 10, 15, 20], "x₁", "f");
    W.html("div", { class: "w-hint" }, A, "白い丸を動かして、r が消える点を探してください。左右の白い丸は同じ点。∇g に掛かる数（P では 3）は、点ごとに変わる。点線は、2 本の矢印を足すと ∇f になることを示す。左の緑の曲線は、白い丸を通る等高線。矢印は、もとの 0.2 倍の長さ");
    const note = W.html("div", { style: "margin-top: .5rem" }, A);
    let x = 1;
    const draw = (keep) => {
      const p = [x, b0 - x], [u, w] = grad(...p), m = (u + w) / 2, r = [u - m, w - m], zero = Math.abs(r[0]) < 1e-9, times = `${minus(m)}∇g`, val = f(...p);
      v.clear();
      v.contour(val, 2.4);
      v.line([box[0], b0 - box[0]], [box[1], b0 - box[1]], "sub-strong", 3.5);
      const tip = [p[0] + K * u, p[1] + K * w];
      if (!zero) { v.line([p[0] + K * m, p[1] + K * m], tip, "muted", 1, true); v.line([p[0] + K * r[0], p[1] + K * r[1]], tip, "muted", 1, true); }
      v.arrow(p, [K * u, K * w], "main", 7);
      v.arrow(p, [K * m, K * m], "sub", zero ? 3 : 7);
      v.arrow(p, [K * r[0], K * r[1]], "accent", 7);
      v.text(tip, zero ? `∇f = ${times}` : "∇f", 6, w < 0 ? 14 : 4);
      if (!zero) { v.text([p[0] + K * m, p[1] + K * m], times, r[0] > 0 ? -4 : 4, r[0] > 0 ? -8 : 14, r[0] > 0 ? "end" : "start"); v.text([p[0] + K * r[0], p[1] + K * r[1]], "r", r[0] > 0 ? 2 : -12, r[0] > 0 ? 18 : -4); }
      const c = handle(v, p, "条件の線の上の点の x₁", x, set, 0.1);
      if (keep) c.focus();
      h.clear();
      h.curve((t) => f(t, b0 - t), -0.2, 3.5, "main-strong", 2.4);
      h.ring([x, val]);
      note.textContent = zero ? "r が 0。条件の線の上をどちらへ動いても、f は増えない" : `r は${r[0] > 0 ? "右下" : "左上"}を向く。その向きへ少し動くと、f が増える`;
    };
    const set = (n, keep) => { x = Math.round(Math.max(0, Math.min(3.4, n)) * 10) / 10; draw(keep); };
    grab(v, () => [x, b0 - x], ([s, t]) => set((s + b0 - t) / 2));
    draw();
  }

  // 条件の値を変えると、最大値はどう変わるか
  {
    const row = W.html("div", { class: "w-row" }, B);
    const v = frame(W.panel(row, "白い丸を動かして、b を変える"), box, 390, 310, ...ticks, "x₁", "x₂", true);
    const h = frame(W.panel(row, "条件の値 b を変えたときの最大値"), [0, 8.6, 0, 27], 300, 310, [0, 1.5, 3, 4.5, 6, 7.5], [0, 10, 20], "条件の値 b", "最大値");
    const note = W.html("div", { style: "margin-top: .5rem" }, B);
    W.html("div", { class: "w-hint" }, B, "b を 4.5 にして、2 つの数を比べてください。緑の曲線は、最大の点を通る等高線。矢印は、もとの 0.4 倍の長さ。∇g は、∇f の横に並べて描いた。∇f の印は、∇g の長さごと");
    let b = b0;
    const K = 0.4;
    const draw = (keep) => {
      const { m, x } = best(b), M = f(...x), n = Math.abs(m);
      v.clear();
      v.contour(M, 2.4);
      v.line([box[0], b - box[0]], [box[1], b - box[1]], "sub-strong", 3.5);
      v.arrow(x, [K * m, K * m], "main", 7);
      for (let i = 1; i < n - 0.1; i++) { const s = K * i * Math.sign(m); v.line([x[0] + s - 0.09, x[1] + s + 0.09], [x[0] + s + 0.09, x[1] + s - 0.09], "text", 1.4); }
      const g = [x[0] + 0.24, x[1] - 0.24];
      v.arrow(g, [K, K], "sub", 3);
      if (n > 0.5) v.text([x[0] + K * m, x[1] + K * m], "∇f", m > 0 ? -6 : -8, m > 0 ? -6 : 16, "end");
      v.text([g[0] + K, g[1] + K], "∇g", 6, 8);
      const c = handle(v, x, "条件の値 b", b, set, 0.3);
      if (keep) c.focus();
      h.clear();
      h.curve((t) => f(...best(t).x), 0, 8.6, "main-strong", 2.4);
      h.line([b - 1.5, M - 1.5 * m], [b + 1.5, M + 1.5 * m], "text", 2);
      h.line([b, M], [b + 1, M], "text", 1.4);
      h.line([b + 1, M], [b + 1, M + m], "text", 1.4);
      h.ring([b, M]);
      h.text([b + 0.5, M], "1", 0, m >= 0 ? 15 : -6, "middle");
      h.text([b + 1, M + m / 2], minus(m), 5, 5);
      v.text(x, "最大の点", -14, m > 0 ? 18 : -12, "end");
      note.textContent = `b = ${minus(b)}。∇f は ∇g の ${minus(m)} 倍（μ = ${minus(m)}）。右のグラフの傾き（接線が、横に 1 進むと上がる分）も ${minus(m)}`;
    };
    const set = (n, keep) => { b = Math.round((Math.round(Math.max(0.9, Math.min(6.9, n)) / 0.3) * 0.3) * 10) / 10; draw(keep); };
    grab(v, () => best(b).x, ([s, t]) => set(s + t));
    draw();
  }
})();
