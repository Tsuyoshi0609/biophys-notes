-- 論理グラフ（_logic/graph.json。.claude/scripts/logic_build.py が作る）を本文に反映する。
-- _quarto.yml の filters で quarto の前に置く（ページをまたぐ参照を、quarto の相互参照より先に書き換えるため）。
--
-- すること:
--   1. 別のページの主張への参照（@thm-x など）を「『ページ名』の定理「名前」」のリンクにする
--      （番号はページの中だけで振るので、番号ではどのページの主張か分からないため）
--   2. 補題・定理・命題・系の末尾に「依る仮定」（推移的に集めた仮定）を足す。.cited なら出典を足す
--   3. 主旋律から外すものを折りたたむ（読みたい人だけが開く。.claude/rules/readability.md・math.md）:
--      :::: {.claims} → 中の種類から「この節の定義」「この節の定義と定理」など（logic_build.py が決める）、::: {.fold title="…"} → その題、証明（.proof）→ 「証明」。
--      折りたたみの中を指すリンクで来たら開く（_theme/folds.html）
--   4. ::: {.part-pages} ::: に、部の入口から同じフォルダのページを目次の順に並べる
--   5. ::: {.site-contents} ::: に、部ごとの全ページの目次を並べる（トップページ）
--   6. ::: {.reading-paths} ::: に、目的ごとの読む順を畳んで並べる（reading_paths.py。progress/plans/reading-paths.toml）
--   7. 用語の印（[**用語**]{.term}）に英語を添えて索引の行き先にし、::: {.term-index} ::: に索引を並べる（terms.py。.claude/rules/writing.md）
--   8. ::: {.logic-graph} ::: に論理グラフを描く（3d-force-graph・three.js。階層は 3 次元で回せる。PCA は 1 つの平面に置いて正面から見る 2 次元）

local graph = nil
local here = nil
local nodes_by_id = {}
local claims_seen = 0   -- このページで、いくつめの .claims か

local function load()
  local dir = quarto.project.directory or "."
  local f = io.open(dir .. "/_logic/graph.json", "r")
  if not f then return end
  graph = quarto.json.decode(f:read("a"))
  f:close()
  for _, n in ipairs(graph.nodes) do nodes_by_id[n.id] = n end
  local input = quarto.doc.input_file or ""
  here = input:sub(#dir + 2)
end

local function prefix()
  local _, depth = here:gsub("/", "")
  return string.rep("../", depth)
end

local function page_title(p)
  local info = graph.pages[p]
  return info and info.title or p
end

local function href(page, id)
  if page == here then return "#" .. id end
  local url = prefix() .. graph.pages[page].url
  return id and (url .. "#" .. id) or url
end

local function node_inlines(n, with_page)
  local text = n.kind_name .. "「" .. n.name .. "」"
  if with_page then text = "『" .. page_title(n.page) .. "』の" .. text end
  return pandoc.Link(pandoc.Inlines(text), href(n.page, n.id))
end

local function page_list(list)
  if not list or #list == 0 then return pandoc.Para(pandoc.Inlines("なし")) end
  local items = {}
  for _, p in ipairs(list) do
    table.insert(items, pandoc.Plain({pandoc.Link(pandoc.Inlines(page_title(p)), href(p))}))
  end
  return pandoc.BulletList(items)
end

local function esc(s)
  return (s:gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;"))
end

-- トップの目次: 部の名前と、その部のページ。ページの無い部は「準備中」
local function contents_html()
  local out = {'<nav class="contents" aria-label="目次">'}
  for _, part in ipairs(graph.parts or {}) do
    local empty = #part.pages == 0
    table.insert(out, '<section class="contents-part' .. (empty and " is-empty" or "") .. '"><h3 class="contents-name"><a href="'
      .. href(part.index) .. '">' .. esc(page_title(part.index)) .. "</a></h3>")
    if empty then
      table.insert(out, '<p class="contents-empty">準備中</p>')
    else
      table.insert(out, '<ul class="contents-pages">')
      for _, p in ipairs(part.pages) do
        table.insert(out, '<li><a href="' .. href(p) .. '">' .. esc(page_title(p)) .. "</a></li>")
      end
      table.insert(out, "</ul>")
    end
    table.insert(out, "</section>")
  end
  table.insert(out, "</nav>")
  return table.concat(out, "\n")
end

-- 目的ごとの読む順: 道 1 本を 1 つの畳みにする。閉じたままで見えるのは、関心・終わりに答えられる問い・ページの数と公開した割合だけ
local function paths_html()
  local out = {'<div class="paths">'}
  for _, path in ipairs(graph.paths or {}) do
    table.insert(out, '<details class="path"><summary><span class="path-name">' .. esc(path.name) .. '</span><span class="path-goal">' .. esc(path.goal)
      .. '</span><span class="path-count">' .. path.total .. " ページ中 " .. path.done .. ' ページ公開</span><span class="path-bar" aria-hidden="true"><i style="width:'
      .. string.format("%.1f", 100 * path.done / path.total) .. '%"></i></span></summary><div class="path-body">')
    local n = 0
    for _, part in ipairs(path.parts) do
      table.insert(out, '<section class="path-part"><p class="path-ask">' .. esc(part.ask) .. '</p><ol start="' .. (n + 1) .. '">')
      for _, p in ipairs(part.pages) do
        n = n + 1
        local dot = '<span class="path-dot" aria-hidden="true">' .. n .. "</span>"
        if p.page then
          table.insert(out, '<li class="is-ready">' .. dot .. '<a href="' .. href(p.page) .. '">' .. esc(p.title) .. "</a></li>")
        else
          table.insert(out, "<li>" .. dot .. "<span>" .. esc(p.title) .. '</span><span class="path-later">作成予定</span></li>')
        end
      end
      table.insert(out, "</ol></section>")
    end
    table.insert(out, "</div></details>")
  end
  table.insert(out, "</div>")
  return table.concat(out, "\n")
end

-- 索引: 用語ごとに、もう一方の言葉と、意味を定義したページ。日本語（五十音順）と英語（アルファベット順）の 2 つを並べ、ボタンで切り替える
local function term_index_html()
  local function list(lang, groups)
    local other = lang == "ja" and "en" or "ja"
    local out = {'<div class="terms-list" data-lang="' .. lang .. '"' .. (lang == "en" and " hidden" or "") .. ">",
      '<div class="terms-cols"><span>用語</span><span>' .. (lang == "ja" and "英語" or "日本語") .. "</span><span>説明のあるページ</span></div>"}
    for _, g in ipairs(groups) do
      table.insert(out, '<section><h2 class="terms-head no-anchor">' .. esc(g.head) .. "</h2><ul>")
      for _, t in ipairs(g.terms) do
        local pages = {}
        for _, p in ipairs(t.pages) do table.insert(pages, '<a href="' .. href(p, t.id) .. '">' .. esc(page_title(p)) .. "</a>") end
        table.insert(out, '<li data-key="' .. esc(t.ja .. "|" .. t.yomi .. "|" .. t.en) .. '"><a class="terms-name" lang="' .. lang .. '" href="' .. href(t.pages[1], t.id) .. '">'
          .. esc(t[lang]) .. '</a><span lang="' .. other .. '">' .. esc(t[other]) .. '</span><span class="terms-page">' .. table.concat(pages, "、") .. "</span></li>")
      end
      table.insert(out, "</ul></section>")
    end
    table.insert(out, "</div>")
    return table.concat(out, "\n")
  end
  return [=[
<div class="terms" id="terms">
<div class="terms-bar">
<div class="terms-lang" role="group" aria-label="索引の言葉">
<button type="button" data-lang="ja" aria-pressed="true">日本語</button><button type="button" data-lang="en" aria-pressed="false">English</button>
</div>
<input type="search" id="terms-search" placeholder="この索引の中を探す" aria-label="この索引の中を探す（日本語・ひらがな・英語）" autocomplete="off">
</div>
]=] .. list("ja", graph.terms.ja) .. "\n" .. list("en", graph.terms.en) .. [=[

<p class="terms-none" hidden>当てはまる用語は、ありません。</p>
</div>
<script>
(() => {
  const box = document.getElementById("terms"), search = document.getElementById("terms-search"), none = box.querySelector(".terms-none");
  const buttons = [...box.querySelectorAll(".terms-lang button")], lists = [...box.querySelectorAll(".terms-list")];
  // 大文字と小文字、カタカナとひらがな、空白と棒の違いを無くして比べる
  const plain = (s) => s.normalize("NFKC").toLowerCase().replace(/[ァ-ヶ]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0x60)).replace(/[\s\u2010-\u2015\-・]/g, "");
  const find = () => {
    const q = plain(search.value);
    lists.forEach((list) => {
      list.querySelectorAll("li").forEach((li) => { li.hidden = !plain(li.dataset.key).includes(q); });
      list.querySelectorAll("section").forEach((s) => { s.hidden = !s.querySelector("li:not([hidden])"); });
    });
    none.hidden = !!lists[0].querySelector("li:not([hidden])");
  };
  const show = (lang) => {
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
    lists.forEach((list) => { list.hidden = list.dataset.lang !== lang; });
  };
  // 選んだ言葉は、用語のページから戻ってきたときも保つ（保存できないブラウザでは、日本語から始まる）
  const keep = (lang) => { try { if (lang) localStorage.setItem("terms-lang", lang); return localStorage.getItem("terms-lang"); } catch (e) { return null; } };
  buttons.forEach((b) => b.addEventListener("click", () => { show(b.dataset.lang); keep(b.dataset.lang); }));
  search.addEventListener("input", find);
  if (keep() === "en") show("en");
  find();
})();
</script>
]=]
end

-- 中身を <details> で包む。HTML でないときは包まない
local function folded(summary, class, blocks)
  if not quarto.doc.is_format("html") then return blocks end
  local out = {pandoc.RawBlock("html", '<details class="' .. class .. '"><summary>' .. esc(summary) .. "</summary>")}
  for _, b in ipairs(blocks) do table.insert(out, b) end
  table.insert(out, pandoc.RawBlock("html", "</details>"))
  return out
end

local function graph_html(height)
  -- 点だけで描く（文字を入れない）。色 = 分野、形 = 種類。名前は点に触れたときだけ下の欄に出す。階層は 3 次元、PCA は 2 次元
  local data = {nodes = {}, links = {}, fields = graph.fields or {}}
  for _, n in ipairs(graph.nodes) do
    table.insert(data.nodes, {id = n.id, kind = n.kind, kind_name = n.kind_name, name = n.name,
      field = n.field, page = page_title(n.page), url = prefix() .. graph.pages[n.page].url .. "#" .. n.id,
      pca = n.pca, layer = n.layer})
    for _, d in ipairs(n.deps) do
      table.insert(data.links, {source = d, target = n.id})
    end
  end
  return [=[
<div class="logic-toolbar" style="display:flex; gap:.5em; align-items:center; margin:.5em 0">
  <button type="button" class="btn btn-sm btn-outline-secondary active" data-layout="sugiyama">階層（Sugiyama 法・3 次元）</button>
  <button type="button" class="btn btn-sm btn-outline-secondary" data-layout="pca">PCA（2 次元）</button>
  <span id="logic-hint" style="font-size:.85em; color:var(--bs-secondary-color)">ドラッグで回す・ホイールで寄る</span>
</div>
<div id="logic-legend" style="font-size:.85em; margin-bottom:.4em"></div>
<div id="logic-cy" style="height:]=] .. (height or "70vh") .. [=[; border:1px solid var(--bs-border-color); border-radius:14px; overflow:hidden; position:relative"></div>
<div id="logic-info" style="min-height:2.5em; margin-top:.5em; font-size:.95em">点に触れると名前が出る。押すと、その主張が依るもの（上流）と、それに依るもの（下流）が残り、ほかは薄くなる。</div>
<script type="importmap">{"imports": {"three": "https://esm.sh/three@0.181.0"}}</script>
<script type="module">
import * as THREE from "three";
import ForceGraph3D from "https://esm.sh/3d-force-graph@1.81.0?deps=three@0.181.0";
const data = ]=] .. quarto.json.encode(data) .. [=[;
// 分野の色。青はリンクだけに使うので入れない（.claude/rules/style.md）。1 番目は差し色の緑
const palette = ["#2f8f5b", "#c98a1b", "#b5543c", "#7a5aa6", "#6b7075", "#8a9a3b", "#a0527a"];
const fieldColor = {}, fieldName = {};
data.fields.forEach((f, i) => { fieldColor[f.id] = palette[i % palette.length]; fieldName[f.id] = f.name; });
// 種類 → 形。凡例の 2 次元の印と、3 次元の立体を対にする
const kinds = [["def", "定義", "ellipse"], ["asm", "仮定", "triangle"], ["law", "法則", "hexagon"],
               ["lem", "補題", "rectangle"], ["prp", "命題", "diamond"], ["thm", "定理", "star"], ["cor", "系", "pentagon"]];
const R = 5;
const solid = {
  def: () => new THREE.SphereGeometry(R, 20, 14),
  asm: () => new THREE.TetrahedronGeometry(R * 1.35),
  law: () => new THREE.CylinderGeometry(R, R, R * 1.4, 6),
  lem: () => new THREE.BoxGeometry(R * 1.5, R * 1.5, R * 1.5),
  prp: () => new THREE.OctahedronGeometry(R * 1.3),
  thm: () => {                              // 凡例の ☆ と同じ 5 つの角の星を厚みのある立体にする
    const sh = new THREE.Shape(), ro = R * 1.6, ri = R * 0.7;
    for (let i = 0; i < 10; i++) {
      const r = i % 2 ? ri : ro, t = Math.PI / 2 + i * Math.PI / 5;
      i ? sh.lineTo(r * Math.cos(t), r * Math.sin(t)) : sh.moveTo(r * Math.cos(t), r * Math.sin(t));
    }
    const g = new THREE.ExtrudeGeometry(sh, {depth: R * 0.8, bevelEnabled: false});
    g.translate(0, 0, -R * 0.4);
    return g;
  },
  cor: () => new THREE.CylinderGeometry(R, R, R * 1.2, 5)};
const svgShape = {
  ellipse: '<circle cx="7" cy="7" r="6"/>', triangle: '<polygon points="7,1 13,13 1,13"/>',
  hexagon: '<polygon points="4,1 10,1 13,7 10,13 4,13 1,7"/>', rectangle: '<rect x="1.5" y="1.5" width="11" height="11"/>',
  diamond: '<polygon points="7,0.5 13.5,7 7,13.5 0.5,7"/>',
  star: '<polygon points="7,0.5 8.8,5 13.5,5.2 9.8,8.2 11.1,13 7,10.3 2.9,13 4.2,8.2 0.5,5.2 5.2,5"/>',
  pentagon: '<polygon points="7,0.5 13.5,5.3 11,13.5 3,13.5 0.5,5.3"/>'};
const svgOf = {}; kinds.forEach(([k, , s]) => svgOf[k] = s);
const icon = (s, fill) => '<svg width="14" height="14" style="vertical-align:-2px" fill="' + fill + '" stroke="#333" stroke-width="0.8">' + svgShape[s] + '</svg>';
const usedKinds = new Set(data.nodes.map(n => n.kind));
document.getElementById("logic-legend").innerHTML =
  data.fields.map(f => '<span style="margin-right:.8em">' + icon("ellipse", fieldColor[f.id]) + " " + f.name + "</span>").join("") +
  '<span style="margin:0 .8em; color:#aaa">|</span>' +
  kinds.filter(([k]) => usedKinds.has(k)).map(([k, name, s]) => '<span style="margin-right:.8em">' + icon(s, "#fff") + " " + name + "</span>").join("");

// 上流・下流（押した点から辺を辿る）
const up = {}, down = {};
data.nodes.forEach(n => { up[n.id] = []; down[n.id] = []; });
data.links.forEach(l => { up[l.target].push(l.source); down[l.source].push(l.target); });
const reach = (start, adj) => { const seen = new Set(), st = [start]; while (st.length) { const v = st.pop(); for (const u of adj[v]) if (!seen.has(u)) { seen.add(u); st.push(u); } } return seen; };

// PCA の座標（第 1・第 2 主成分）。z = 0 の平面に置く。同じ座標に重なった点は、小さな円の上に等間隔に並べる（決まった並べ方）
const span = Math.max(...[0, 1].map(a => Math.max(...data.nodes.map(n => n.pca[a])) - Math.min(...data.nodes.map(n => n.pca[a]))), 1e-9);
const S = 160 / span, groups = {};
data.nodes.forEach(n => { const k = n.pca.map(x => x.toFixed(4)).join(","); (groups[k] = groups[k] || []).push(n); });
Object.values(groups).forEach(g => g.forEach((n, i) => {
  const r = g.length > 1 ? 9 : 0, t = 2 * Math.PI * i / g.length;
  n.pcaPos = [n.pca[0] * S + r * Math.cos(t), n.pca[1] * S + r * Math.sin(t), 0];
}));

const box = document.getElementById("logic-cy");
const bg = getComputedStyle(document.body).backgroundColor || "#ffffff";
const mats = {};
const Graph = new ForceGraph3D(box, {controlType: "orbit"})
  .width(box.clientWidth).height(box.clientHeight)
  .backgroundColor(bg)
  .showNavInfo(false)
  .graphData({nodes: data.nodes, links: data.links})
  .nodeId("id")
  .nodeLabel(() => "")
  .nodeThreeObject(n => {
    const m = new THREE.MeshLambertMaterial({color: fieldColor[n.field] || "#999", transparent: true, opacity: 1});
    mats[n.id] = m;
    return new THREE.Mesh(solid[n.kind](), m);
  })
  .linkColor(() => "#b9b9b9").linkOpacity(0.55).linkWidth(0)
  .linkDirectionalArrowLength(3.5).linkDirectionalArrowRelPos(1).linkDirectionalArrowColor(() => "#9a9a9a")
  .dagMode("td").dagLevelDistance(38)
  .cooldownTicks(200);
Graph.d3Force("charge").strength(-60);
Graph.onEngineStop(() => Graph.zoomToFit(400, 30));

const info = document.getElementById("logic-info");
const describe = (n, withLink) =>
  '<b>' + n.kind_name + "「" + n.name + "」</b>（" + (fieldName[n.field] || n.field) + "・『" + n.page + "』）" +
  (withLink ? ' — <a href="' + n.url + '">ページを開く</a>' : "");
let selected = null;
const paint = () => {
  const keep = selected ? new Set([selected.id, ...reach(selected.id, up), ...reach(selected.id, down)]) : null;
  data.nodes.forEach(n => { if (mats[n.id]) mats[n.id].opacity = !keep || keep.has(n.id) ? 1 : 0.12; });
  const lit = l => keep && keep.has(l.source.id ?? l.source) && keep.has(l.target.id ?? l.target);
  Graph.linkColor(l => !keep ? "#b9b9b9" : lit(l) ? "#555555" : "#eeeeee")
       .linkDirectionalArrowColor(l => !keep ? "#9a9a9a" : lit(l) ? "#555555" : "#eeeeee");
};
Graph.onNodeHover(n => { box.style.cursor = n ? "pointer" : "default"; if (!selected && n) info.innerHTML = describe(n, false); });
Graph.onNodeClick(n => {
  selected = n; paint();
  info.innerHTML = describe(n, true) + "　上流 " + reach(n.id, up).size + " 個・下流 " + reach(n.id, down).size + " 個";
});
Graph.onBackgroundClick(() => { selected = null; paint(); });

// PCA は 2 次元: 平面を正面（+z の側）から見る向きにカメラを置き、回転を止めて、ドラッグを平行移動にする。階層に戻すと回転を戻す
const controls = Graph.controls(), hint = document.getElementById("logic-hint");
const setLayout = (name) => {
  const flat = name === "pca";
  if (flat) {
    Graph.dagMode(null);
    data.nodes.forEach(n => { [n.fx, n.fy, n.fz] = n.pcaPos; });
    Graph.cameraPosition({x: 0, y: 0, z: 400}, {x: 0, y: 0, z: 0}, 0);
  } else {
    data.nodes.forEach(n => { n.fx = n.fy = n.fz = undefined; });
    Graph.dagMode("td");
  }
  controls.enableRotate = !flat;
  controls.mouseButtons.LEFT = flat ? THREE.MOUSE.PAN : THREE.MOUSE.ROTATE;
  controls.touches.ONE = flat ? THREE.TOUCH.PAN : THREE.TOUCH.ROTATE;
  hint.textContent = flat ? "ドラッグで動かす・ホイールで寄る" : "ドラッグで回す・ホイールで寄る";
  Graph.d3ReheatSimulation();
  setTimeout(() => Graph.zoomToFit(500, 30), 700);
};
document.querySelectorAll(".logic-toolbar button").forEach(btn => btn.addEventListener("click", () => {
  document.querySelectorAll(".logic-toolbar button").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  setLayout(btn.dataset.layout);
}));
new ResizeObserver(() => Graph.width(box.clientWidth).height(box.clientHeight)).observe(box);
</script>
]=]
end

local function statement_extra(n)
  local out = {}
  if n.cited and n.source ~= "" then
    table.insert(out, pandoc.Para({pandoc.Emph(pandoc.Inlines("出典: " .. n.source))}))
  end
  if (n.kind == "lem" or n.kind == "thm" or n.kind == "prp" or n.kind == "cor") and #n.assumptions > 0 then
    local inl = {pandoc.Emph(pandoc.Inlines("依る仮定・法則: "))}
    for i, a in ipairs(n.assumptions) do
      if i > 1 then table.insert(inl, pandoc.Str("、")) end
      local an = nodes_by_id[a]
      table.insert(inl, node_inlines(an, an.page ~= here))
    end
    table.insert(out, pandoc.Div(pandoc.Para(inl), pandoc.Attr("", {"logic-assumptions"})))
  end
  return out
end

return {
  {
    Pandoc = function(doc)
      load()
      if not graph then return nil end
      return doc:walk({
        Cite = function(el)
          if #el.citations ~= 1 then return nil end
          local lab = graph.labels[el.citations[1].id]
          if not lab or lab.page == here or not lab.node then return nil end
          local n = nodes_by_id[lab.node]
          if not n or n.id ~= el.citations[1].id then return nil end
          return node_inlines(n, true)
        end,
        Span = function(el)
          -- 用語の印: 「用語（English）」にして、索引から来られるように id を付ける
          if not el.classes:includes("term") then return nil end
          local t = graph.terms.names[el.attributes["name"] or pandoc.utils.stringify(el)]
          if not t then return nil end
          return {pandoc.Span(el.content, pandoc.Attr(t.id, {"term"})), pandoc.Str("（"),
                  pandoc.Span(pandoc.Inlines(t.en), pandoc.Attr("", {}, {lang = "en"})), pandoc.Str("）")}
        end,
        Div = function(el)
          if el.classes:includes("claims") then
            claims_seen = claims_seen + 1
            local info = graph.pages and graph.pages[here]
            local title = info and info.claims and info.claims[claims_seen]
            return folded(title or "この節の定義と定理", "claims", {el})
          elseif el.classes:includes("fold") then
            return folded(el.attributes["title"] or "詳しく", "fold", {el})
          elseif el.classes:includes("part-pages") then
            -- 部の入口: 同じフォルダのページを目次（_quarto.yml）の順に並べる。ページを足しても入口を直さずに済む
            local dir = here:match("^(.*)/[^/]*$") or ""
            local list = {}
            for _, p in ipairs(graph.order or {}) do
              if p ~= here and (p:match("^(.*)/[^/]*$") or "") == dir then table.insert(list, p) end
            end
            if #list == 0 then return pandoc.Div({pandoc.Para(pandoc.Inlines("準備中。"))}, el.attr) end
            return pandoc.Div({page_list(list)}, el.attr)
          elseif el.classes:includes("site-contents") then
            return pandoc.RawBlock("html", contents_html())
          elseif el.classes:includes("reading-paths") then
            return pandoc.RawBlock("html", paths_html())
          elseif el.classes:includes("term-index") then
            return pandoc.RawBlock("html", term_index_html())
          elseif el.classes:includes("logic-graph") then
            return pandoc.RawBlock("html", graph_html(el.attributes["height"]))
          end
          return nil
        end,
      })
    end,
  },
  {
    -- Quarto は定理などの ::: を利用者のフィルタより前に自分の節点（Theorem）に変える。Div では捕まらない
    Theorem = function(el)
      if not graph then return nil end
      local n = nodes_by_id[el.identifier]
      if not n or n.page ~= here then return nil end
      for _, b in ipairs(statement_extra(n)) do el.div.content:insert(b) end
      return el
    end,
    -- 証明は、読みたい人だけが開く
    Proof = function(el)
      if not quarto.doc.is_format("html") then return nil end
      el.div.content:insert(1, pandoc.RawBlock("html", '<details class="proof-fold"><summary>証明</summary>'))
      el.div.content:insert(pandoc.RawBlock("html", "</details>"))
      return el
    end,
  },
}
