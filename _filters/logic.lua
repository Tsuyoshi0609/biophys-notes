-- 論理グラフ（_logic/graph.json。.claude/scripts/logic_build.py が作る）を本文に反映する。
-- _quarto.yml の filters で quarto の前に置く（ページをまたぐ参照を、quarto の相互参照より先に書き換えるため）。
--
-- すること:
--   1. 別のページの主張への参照（@thm-x など）を「『ページ名』の定理「名前」」のリンクにする
--      （番号はページの中だけで振るので、番号ではどのページの主張か分からないため）
--   2. 補題・定理・命題・系の末尾に「依る仮定」（推移的に集めた仮定）を足す。.cited なら出典を足す
--   3. ::: {.prereq} ::: に前提のページ、::: {.used-in} ::: にこのページを使うページを入れる
--   4. ::: {.logic-graph} ::: に論理グラフ（cytoscape.js）を描く

local graph = nil
local here = nil
local nodes_by_id = {}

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

local function graph_html(height)
  -- 点だけで描く（文字を入れない）。色 = 分野、形 = 種類。名前は点に触れたときだけ下の欄に出す
  local data = {nodes = {}, edges = {}, fields = graph.fields or {}}
  for _, n in ipairs(graph.nodes) do
    table.insert(data.nodes, {data = {id = n.id, kind = n.kind, kind_name = n.kind_name, name = n.name,
      field = n.field, page = page_title(n.page), url = prefix() .. graph.pages[n.page].url .. "#" .. n.id,
      px = n.pca[1], py = n.pca[2]}})
    for _, d in ipairs(n.deps) do
      table.insert(data.edges, {data = {id = d .. "->" .. n.id, source = d, target = n.id}})
    end
  end
  return [=[
<div class="logic-toolbar" style="display:flex; gap:.5em; align-items:center; margin:.5em 0">
  <button type="button" class="btn btn-sm btn-outline-secondary active" data-layout="sugiyama">階層（Sugiyama 法）</button>
  <button type="button" class="btn btn-sm btn-outline-secondary" data-layout="pca">PCA（2 次元）</button>
</div>
<div id="logic-legend" style="font-size:.85em; margin-bottom:.4em"></div>
<div id="logic-cy" style="height:]=] .. (height or "70vh") .. [=[; border:1px solid var(--bs-border-color); border-radius:14px"></div>
<div id="logic-info" style="min-height:2.5em; margin-top:.5em; font-size:.95em">点に触れると名前が出る。押すと、その主張が依るもの（上流）と、それに依るもの（下流）が残り、ほかは薄くなる。</div>
<script src="https://unpkg.com/cytoscape@3.30.2/dist/cytoscape.min.js"></script>
<script src="https://unpkg.com/dagre@0.8.5/dist/dagre.min.js"></script>
<script src="https://unpkg.com/cytoscape-dagre@2.5.0/cytoscape-dagre.js"></script>
<script>
(function () {
  const data = ]=] .. quarto.json.encode(data) .. [=[;
  // 分野の色。青はリンクだけに使うので入れない（.claude/rules/style.md）。1 番目は差し色の緑
  const palette = ["#2f8f5b", "#c98a1b", "#b5543c", "#7a5aa6", "#6b7075", "#8a9a3b", "#a0527a"];
  const fieldColor = {}, fieldName = {};
  data.fields.forEach((f, i) => { fieldColor[f.id] = palette[i % palette.length]; fieldName[f.id] = f.name; });
  const kinds = [["def", "定義", "ellipse"], ["asm", "仮定", "triangle"], ["law", "法則", "hexagon"],
                 ["lem", "補題", "rectangle"], ["prp", "命題", "diamond"], ["thm", "定理", "star"], ["cor", "系", "pentagon"]];
  const shape = {}; kinds.forEach(([k, , s]) => shape[k] = s);
  const svgShape = {
    ellipse: '<circle cx="7" cy="7" r="6"/>', triangle: '<polygon points="7,1 13,13 1,13"/>',
    hexagon: '<polygon points="4,1 10,1 13,7 10,13 4,13 1,7"/>', rectangle: '<rect x="1.5" y="1.5" width="11" height="11"/>',
    diamond: '<polygon points="7,0.5 13.5,7 7,13.5 0.5,7"/>',
    star: '<polygon points="7,0.5 8.8,5 13.5,5.2 9.8,8.2 11.1,13 7,10.3 2.9,13 4.2,8.2 0.5,5.2 5.2,5"/>',
    pentagon: '<polygon points="7,0.5 13.5,5.3 11,13.5 3,13.5 0.5,5.3"/>'};
  const icon = (s, fill) => '<svg width="14" height="14" style="vertical-align:-2px" fill="' + fill + '" stroke="#333" stroke-width="0.8">' + svgShape[s] + '</svg>';
  const usedKinds = new Set(data.nodes.map(n => n.data.kind));
  document.getElementById("logic-legend").innerHTML =
    data.fields.map(f => '<span style="margin-right:.8em">' + icon("ellipse", fieldColor[f.id]) + " " + f.name + "</span>").join("") +
    '<span style="margin:0 .8em; color:#aaa">|</span>' +
    kinds.filter(([k]) => usedKinds.has(k)).map(([k, name, s]) => '<span style="margin-right:.8em">' + icon(s, "#fff") + " " + name + "</span>").join("");

  // PCA: 同じ座標に重なった点は、小さな円の上に等間隔に並べる（決まった並べ方）
  const groups = {};
  data.nodes.forEach(n => { const key = n.data.px.toFixed(4) + "," + n.data.py.toFixed(4); (groups[key] = groups[key] || []).push(n); });
  const xs = data.nodes.map(n => n.data.px), ys = data.nodes.map(n => n.data.py);
  const span = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys), 1e-9);
  const scale = 500 / span, pcaPos = {};
  Object.values(groups).forEach(g => g.forEach((n, i) => {
    const r = g.length > 1 ? 14 : 0, t = 2 * Math.PI * i / g.length;
    pcaPos[n.data.id] = {x: n.data.px * scale + r * Math.cos(t), y: -n.data.py * scale + r * Math.sin(t)};
  }));

  const layouts = {
    // dagre は Sugiyama の枠組み（層の割り当て → 交差を減らす並べ替え → 座標の割り当て）で描く
    sugiyama: {name: "dagre", rankDir: "TB", ranker: "network-simplex", nodeSep: 18, rankSep: 45, animate: true, animationDuration: 400},
    pca: {name: "preset", positions: (node) => pcaPos[node.id()], fit: true, padding: 30, animate: true, animationDuration: 400}
  };
  const cy = cytoscape({
    container: document.getElementById("logic-cy"),
    elements: data.nodes.concat(data.edges),
    layout: layouts.sugiyama,
    wheelSensitivity: 0.3,
    maxZoom: 1.6,
    style: [
      {selector: "node", style: {"width": 16, "height": 16, "label": "",
        "shape": (e) => shape[e.data("kind")] || "ellipse",
        "background-color": (e) => fieldColor[e.data("field")] || "#999",
        "border-width": 1, "border-color": "#00000055"}},
      {selector: "edge", style: {"curve-style": "bezier", "target-arrow-shape": "triangle", "arrow-scale": 0.7,
        "width": 1, "line-color": "#c8c8c8", "target-arrow-color": "#c8c8c8"}},
      {selector: ".focus", style: {"width": 24, "height": 24, "border-width": 3, "border-color": "#000"}},
      {selector: "edge.lit", style: {"line-color": "#666", "target-arrow-color": "#666", "width": 1.6}},
      {selector: ".faded", style: {"opacity": 0.15}}
    ]
  });
  const info = document.getElementById("logic-info");
  const describe = (n, withLink) => {
    const d = n.data();
    return '<b>' + d.kind_name + "「" + d.name + "」</b>（" + (fieldName[d.field] || d.field) + "・『" + d.page + "』）" +
      (withLink ? ' — <a href="' + d.url + '">ページを開く</a>' : "");
  };
  let selected = null;
  cy.on("mouseover", "node", (ev) => { if (!selected) info.innerHTML = describe(ev.target, false); });
  cy.on("tap", "node", (ev) => {
    const n = ev.target; selected = n;
    cy.elements().removeClass("focus lit faded");
    const keep = n.predecessors().union(n.successors()).union(n);
    cy.elements().not(keep).addClass("faded");
    keep.edges().addClass("lit"); n.addClass("focus");
    info.innerHTML = describe(n, true) + "　上流 " + n.predecessors().nodes().length + " 個・下流 " + n.successors().nodes().length + " 個";
  });
  cy.on("tap", (ev) => { if (ev.target === cy) { selected = null; cy.elements().removeClass("focus lit faded"); } });
  document.querySelectorAll(".logic-toolbar button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll(".logic-toolbar button").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    cy.layout(layouts[btn.dataset.layout]).run();
  }));
})();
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
        Div = function(el)
          if el.classes:includes("prereq") then
            local info = graph.pages[here]
            return pandoc.Div({page_list(info and info.prereq)}, el.attr)
          elseif el.classes:includes("used-in") then
            local info = graph.pages[here]
            return pandoc.Div({page_list(info and info.used_in)}, el.attr)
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
  },
}
