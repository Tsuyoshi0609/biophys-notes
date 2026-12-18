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

local function graph_html()
  local data = {nodes = {}, edges = {}}
  for _, n in ipairs(graph.nodes) do
    table.insert(data.nodes, {data = {id = n.id, label = n.kind_name .. "\n" .. n.name, kind = n.kind,
      page = page_title(n.page), url = prefix() .. graph.pages[n.page].url .. "#" .. n.id}})
    for _, d in ipairs(n.deps) do
      table.insert(data.edges, {data = {id = d .. "->" .. n.id, source = d, target = n.id}})
    end
  end
  return [[
<div class="logic-help">ノードを押すと、その主張が依るもの（上流）を橙、それに依るもの（下流）を青で示す。もう一度押すとページを開く。</div>
<div id="logic-cy" style="height:75vh; border:1px solid #ddd; border-radius:6px"></div>
<script src="https://unpkg.com/cytoscape@3.30.2/dist/cytoscape.min.js"></script>
<script src="https://unpkg.com/dagre@0.8.5/dist/dagre.min.js"></script>
<script src="https://unpkg.com/cytoscape-dagre@2.5.0/cytoscape-dagre.js"></script>
<script>
(function () {
  const data = ]] .. quarto.json.encode(data) .. [[;
  const color = {def: "#6c8ebf", asm: "#b85450", lem: "#999999", thm: "#d79b00", prp: "#82b366", cor: "#9673a6"};
  const cy = cytoscape({
    container: document.getElementById("logic-cy"),
    elements: data.nodes.concat(data.edges),
    layout: {name: "dagre", rankDir: "TB", nodeSep: 20, rankSep: 50},
    style: [
      {selector: "node", style: {"label": "data(label)", "text-wrap": "wrap", "text-max-width": 140, "font-size": 11,
        "text-valign": "center", "shape": "round-rectangle", "width": 150, "height": 44,
        "background-color": "#fff", "border-width": 2, "border-color": (e) => color[e.data("kind")] || "#333"}},
      {selector: "edge", style: {"curve-style": "bezier", "target-arrow-shape": "triangle", "width": 1.5,
        "line-color": "#bbb", "target-arrow-color": "#bbb"}},
      {selector: ".up", style: {"background-color": "#ffe6cc"}},
      {selector: ".down", style: {"background-color": "#dae8fc"}},
      {selector: ".focus", style: {"background-color": "#fff2a8", "border-width": 4}},
      {selector: ".faded", style: {"opacity": 0.25}}
    ]
  });
  let last = null;
  cy.on("tap", "node", (ev) => {
    const n = ev.target;
    if (last === n.id()) { window.location.href = n.data("url"); return; }
    last = n.id();
    cy.elements().removeClass("up down focus faded");
    const up = n.predecessors(), down = n.successors();
    cy.elements().not(up).not(down).not(n).addClass("faded");
    up.nodes().addClass("up"); down.nodes().addClass("down"); n.addClass("focus");
  });
  cy.on("tap", (ev) => { if (ev.target === cy) { last = null; cy.elements().removeClass("up down focus faded"); } });
})();
</script>
]]
end

local function statement_extra(n)
  local out = {}
  if n.cited and n.source ~= "" then
    table.insert(out, pandoc.Para({pandoc.Emph(pandoc.Inlines("出典: " .. n.source))}))
  end
  if (n.kind == "lem" or n.kind == "thm" or n.kind == "prp" or n.kind == "cor") and #n.assumptions > 0 then
    local inl = {pandoc.Emph(pandoc.Inlines("依る仮定: "))}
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
            return pandoc.RawBlock("html", graph_html())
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
