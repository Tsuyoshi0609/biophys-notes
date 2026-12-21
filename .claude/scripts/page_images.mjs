// ページを、読む人が見る見た目のまま画像にする（スキル lesson-review の読み手に渡す）。
//   node .claude/scripts/page_images.mjs <部>/<名前>.html <出力のフォルダ>
// _site/ を読むので、先に ./scripts/render.sh を打つ。本文の列だけを、段落・式・図の途中で切らずに、上から順に分ける。
// 図と部品のすぐ後では必ず切る。1 画面ずつ読む人に、図の後の説明を見せる前に、図だけで何が読めたかを書かせるため。
// 埋めた図（iframe）は、読み込みと、部品だけを残して高さを合わせる処理（_theme/frames.html）が終わるまで待つ。30 秒で終わらなければ、撮らずに 1 で終わる。
// 出力: pc-01.png…（幅 1280 の画面の本文）、phone-01.png…（幅 390）。式の誤り・枠の右で切れて見えない式・console の誤り・横のはみ出しも報告する。
// Chrome の場所が違うときは、環境変数 CHROME で渡す。Node 22 以上・依存なし。
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { extname, join, normalize, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const [page, outArg] = process.argv.slice(2);
if (!page || !outArg) { console.error("使い方: node .claude/scripts/page_images.mjs <部>/<名前>.html <出力のフォルダ>"); process.exit(2); }
const site = resolve(fileURLToPath(new URL("../../_site", import.meta.url))), out = resolve(outArg);
statSync(join(site, page));
mkdirSync(out, { recursive: true });

const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".woff": "font/woff", ".woff2": "font/woff2" };
const server = createServer((req, res) => {
  let path = join(site, normalize(decodeURIComponent(new URL(req.url, "http://x").pathname)));
  try { if (statSync(path).isDirectory()) path = join(path, "index.html"); const body = readFileSync(path); res.writeHead(200, { "content-type": TYPES[extname(path)] || "application/octet-stream" }); res.end(body); }
  catch { res.writeHead(404); res.end(); }
});
await new Promise((ok) => server.listen(0, "127.0.0.1", ok));

const profile = mkdtempSync(join(tmpdir(), "page-images-"));
const chrome = spawn(process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--hide-scrollbars", "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
const finish = async (code) => { chrome.kill(); await new Promise((ok) => chrome.exitCode === null ? chrome.on("exit", ok) : ok()); rmSync(profile, { recursive: true, force: true, maxRetries: 5 }); server.close(); process.exit(code); };
setTimeout(() => { console.error("90 秒で終わらなかったので止めた"); finish(1); }, 90000).unref();
const address = await new Promise((ok, ng) => { let s = ""; chrome.on("error", ng); chrome.stderr.on("data", (d) => { s += d; const m = s.match(/DevTools listening on (ws:\/\/\S+)/); if (m) ok(m[1]); }); });
const target = (await (await fetch(`http://127.0.0.1:${new URL(address).port}/json`)).json()).find((t) => t.type === "page");
const sock = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((ok) => sock.addEventListener("open", ok));
let id = 0, errors = [];
const waiting = new Map(), events = new Map();
sock.addEventListener("message", (e) => {
  const m = JSON.parse(e.data);
  if (m.id) { waiting.get(m.id)(m); waiting.delete(m.id); return; }
  if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && !(m.params.entry.url || "").endsWith("/favicon.ico")) errors.push(`${m.params.entry.text} ${m.params.entry.url || ""}`);
  events.get(m.method)?.(); events.delete(m.method);
});
const send = (method, params = {}) => new Promise((ok, ng) => { waiting.set(++id, (m) => m.error ? ng(new Error(`${method}: ${m.error.message}`)) : ok(m.result)); sock.send(JSON.stringify({ id, method, params })); });
const js = async (expression) => { const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description); return r.result.value; };
// 画面の外まで一度に撮ると、描き終えていない所が白く欠けることがある。画面の高さを 1 枚の高さの上限に合わせ、撮る所を画面の中に入れてから撮る
// 埋めた図は、画面に近づくまで読み込まれず（loading="lazy"）、読み込みの後に、部品だけを残して高さが変わる（_theme/frames.html）。
// 待たずに測ると、部品の元のページの冒頭が写り、後の図の高さもずれる。全部を読み込ませ、本文と図の高さが 0.5 秒変わらなくなるまで待つ
const framesSettled = `(async () => {
  const frames = [...document.querySelectorAll("main iframe")], began = performance.now();
  frames.forEach((f) => { f.loading = "eager"; });
  const state = (f) => {
    let d; try { d = f.contentDocument; } catch (e) { d = null; }
    if (!d) return "";                                       // 別の源のページは、中を確かめられない
    if (d.URL === "about:blank" && f.src) return "読み込んでいない";
    if (d.readyState !== "complete") return "読み込みの途中";
    if (!f.dataset.anchor) return "";
    const part = d.getElementById(f.dataset.anchor);
    if (!part) return "部品 " + f.dataset.anchor + " が無い";
    if (!f.dataset.fitted) return "部品だけの表示になっていない";
    if (d.fonts.status !== "loaded") return "字体の読み込みの途中";
    if (f.contentWindow.MathJax?.startup?.promise && !f.dataset.typeset) { f.contentWindow.MathJax.startup.promise.then(() => { f.dataset.typeset = "1"; }); return "式の途中"; }
    return Math.abs(f.offsetHeight - Math.ceil(part.getBoundingClientRect().bottom + f.contentWindow.scrollY + 16)) > 2 ? "高さが合っていない" : "";
  };
  let last = "", since = began;
  for (;;) {
    const now = performance.now(), bad = frames.map((f) => [f.getAttribute("src") + "#" + (f.dataset.anchor || ""), state(f)]).filter((x) => x[1]);
    if (document.fonts.status !== "loaded") bad.push(["本文", "字体の読み込みの途中"]);
    const heights = [document.querySelector("main"), ...frames].map((e) => e.offsetHeight).join();
    if (bad.length || heights !== last) { last = heights; since = now; }
    else if (now - since >= 500) break;
    if (now - began > 30000) return bad.map((x) => x.join(": ")).join("、") || "高さが変わり続けている";
    await new Promise((ok) => setTimeout(ok, 50));
  }
  return "";
})()`;
const shoot = async (clip) => {
  await js(`new Promise((ok) => { scrollTo(0, ${clip.y}); requestAnimationFrame(() => requestAnimationFrame(() => ok(true))); })`);
  return (await send("Page.captureScreenshot", { format: "png", clip: { ...clip, scale: 1 } })).data;
};

try {
  for (const m of ["Page.enable", "Runtime.enable", "Log.enable"]) await send(m);
  for (const [name, width, high, tall] of [["pc", 1280, 1300, 1300], ["phone", 390, 1500, 1500]]) {
    errors = [];
    await send("Emulation.setDeviceMetricsOverride", { width, height: high, deviceScaleFactor: name === "pc" ? 1 : 1.5, mobile: name === "phone" });
    const loaded = new Promise((ok) => events.set("Page.loadEventFired", ok));
    await send("Page.navigate", { url: `http://127.0.0.1:${server.address().port}/${page}` });
    await loaded;
    await js("Promise.all([...document.images].map((i) => { i.loading = 'eager'; return i.decode().catch(() => 0); }))");
    await js("Promise.all([document.fonts.ready, window.MathJax?.startup?.promise]).then(() => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(() => ok(true)))))");
    const unsettled = await js(framesSettled);
    if (unsettled) throw new Error(`ページと埋めた図が、30 秒で描き終わらなかった（${unsettled}）`);
    // 上に貼り付く帯を外し、切ってよい高さ（段落・項目・式・図・表・見出し・部品の頭）を集める
    const at = await js(`(() => {
      document.querySelectorAll("#quarto-header").forEach((e) => { e.style.position = "absolute"; });
      const main = document.querySelector("main"), box = main.getBoundingClientRect(), top = (e) => e.getBoundingClientRect().top + scrollY;
      const cuts = [...main.querySelectorAll("p, li, h1, h2, h3, table, .cell, .widget, iframe, details, mjx-container[display], div[class*=callout]")]
        .filter((e) => e.offsetParent && !e.parentElement.closest("table, .cell, .widget, figure, .quarto-figure, mjx-container, details:not([open])")).map(top);
      const last = main.querySelector(".page-navigation, nav.page-navigation") || null;
      return { left: Math.max(0, box.left - 16), right: Math.min(innerWidth, box.right + 16), top: top(main), bottom: last ? top(last) : box.bottom + scrollY,
               cuts: cuts.sort((a, b) => a - b), after: [...main.querySelectorAll("figure, .widget")].filter((e) => e.offsetParent).map((e) => e.getBoundingClientRect().bottom + scrollY).map((b) => cuts.find((c) => c >= b - 2)).filter(Boolean), whole: [...main.querySelectorAll("figure, .widget")].filter((e) => e.offsetParent).map((e) => e.getBoundingClientRect()).map((b) => [b.top + scrollY, b.bottom + scrollY]), bad: document.querySelectorAll("mjx-merror").length,
               cutoff: [...main.querySelectorAll("mjx-container[display]")].filter((e) => { if (!e.offsetParent) return false; let b = e; while (b !== main && !/auto|scroll|hidden/.test(getComputedStyle(b).overflowX)) b = b.parentElement; return b.scrollWidth > b.clientWidth + 1; }).map((e) => Math.round(top(e))), wide: document.documentElement.scrollWidth };
    })()`);
    let y = Math.max(0, at.top - 8), n = 0;
    while (y < at.bottom - 1) {
      const limit = y + tall, cut = at.cuts.filter((c) => c > y + 40 && c - 6 <= limit && !at.whole.some(([a, b]) => c > a + 8 && c < b - 8)).at(-1);
      const stop = at.after.find((c) => c > y + 40 && c <= limit);
      const end = stop ? stop - 6 : at.bottom <= limit ? at.bottom : (cut ? cut - 6 : limit);
      writeFileSync(join(out, `${name}-${String(++n).padStart(2, "0")}.png`), Buffer.from(await shoot({ x: at.left, y, width: at.right - at.left, height: end - y }), "base64"));
      y = end;
    }
    console.log(`${name}: ${n} 枚、高さ ${Math.round(at.bottom - at.top)} px、式の誤り ${at.bad}、右で切れた式 ${at.cutoff.length}${at.cutoff.length ? `（上から ${at.cutoff.join("・")} px）` : ""}、横のはみ出し ${Math.max(0, at.wide - width)} px、console の誤り ${errors.length}${errors.length ? "\n  " + errors.join("\n  ") : ""}`);
  }
  await finish(0);
} catch (e) { console.error(e); await finish(1); }
