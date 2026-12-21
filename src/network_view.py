"""Draw the supply chain as an interactive network (pyvis / vis.js).

Companies sit in fixed columns left to right by supply stage. Color shows damage
(gray -> amber -> orange -> red) or, in country view, where the factories are.
Hovering a company highlights its suppliers (blue arrows) and customers (purple arrows).
"""
from pyvis.network import Network

from src.data import COLUMNS

# One damage scale used everywhere in the app.
DAMAGE_BINS = [
    (0.005, "#D0D5DD", "#1F2328", "Unaffected"),
    (0.15, "#F5B83D", "#1F2328", "Small hit (under 15%)"),
    (0.40, "#EF7D22", "#FFFFFF", "Medium hit (15-40%)"),
    (1.01, "#D63C3C", "#FFFFFF", "Big hit (40%+)"),
]

COUNTRY_COLORS = {
    "Taiwan": "#E03131", "Japan": "#F59F00", "South Korea": "#1C7ED6",
    "United States": "#2B8A3E", "Netherlands": "#AE3EC9", "China": "#C2255C",
    "United Kingdom": "#0B7285", "Global": "#868E96",
}

SUPPLIER_EDGE = "#1C7ED6"
CUSTOMER_EDGE = "#7048E8"
X_GAP, Y_GAP = 218, 80


def damage_style(d):
    for limit, fill, font, label in DAMAGE_BINS:
        if d < limit:
            return fill, font, label
    return DAMAGE_BINS[-1][1:]


def positions(companies):
    """x from the stage column; y spread evenly within each column, grouped by step."""
    pos = {}
    for col, group in companies.groupby("column"):
        group = group.sort_values(["step", "name"])
        n = len(group)
        for i, cid in enumerate(group.index):
            pos[cid] = (col * X_GAP, (i - (n - 1) / 2) * Y_GAP)
    return pos


def _tooltip(cid, row, damage, G):
    lines = [f"{row['name']}  ({row['step']})", f"Factories: {row['country']}",
             f"Damage: {damage.get(cid, 0):.0%}", ""]
    sups = sorted(G.predecessors(cid), key=lambda s: -G[s][cid]["weight"])[:6]
    if sups:
        lines.append("Depends on:")
        for s in sups:
            e = G[s][cid]
            tag = e["status"]
            src = e['source'] if len(e['source']) <= 60 else e['source'][:58].rsplit(' ', 1)[0] + '…'
            lines.append(f"  {G.nodes[s]['name']}: {e['weight']:.2f} ({tag}) · {src} [{e['source_date']}]")
    return "\n".join(lines)


def build_html(data, G, damage, shocked, view="damage", height=640):
    companies = data["companies"]
    pos = positions(companies)
    net = Network(height=f"{height}px", width="100%", directed=True, bgcolor="#FFFFFF",
                  cdn_resources="in_line")

    top = min(y for _, y in pos.values()) - 95
    for col, title in COLUMNS.items():
        net.add_node(f"hdr_{col}", label=title.upper(), x=col * X_GAP, y=top, shape="text",
                     physics=False, font={"size": 19, "color": "#475467", "face": "Inter, Helvetica, Arial, sans-serif"}, isHeader=True)

    for cid, row in companies.iterrows():
        d = damage.get(cid, 0)
        fill, font, _ = damage_style(d)
        if view == "country":
            fill, font = COUNTRY_COLORS.get(row["country"], "#868E96"), "#FFFFFF"
        label = row["name"] + (f"\n−{d:.0%}" if d >= 0.005 else "")
        x, y = pos[cid]
        net.add_node(cid, label=label, x=x, y=y, physics=False, shape="box",
                     color={"background": fill, "border": "#101828" if cid in shocked else fill,
                            "highlight": {"background": fill, "border": "#101828"},
                            "hover": {"background": fill, "border": "#101828"}},
                     borderWidth=4 if cid in shocked else 1,
                     font={"size": 19, "color": font, "face": "Inter, Helvetica, Arial, sans-serif"},
                     margin=8, widthConstraint={"minimum": 142, "maximum": 160},
                     title=_tooltip(cid, row, damage, G))

    for s, c, e in G.edges(data=True):
        flow = damage.get(s, 0) * e["weight"]
        if flow >= 0.01 and view == "damage":
            color = damage_style(flow)[0]
            width = 1.5 + 3 * e["weight"]
        else:
            color = "rgba(152,162,179,0.22)"
            width = 0.6 + 1.2 * e["weight"]
        tag = "ESTIMATE" if e["status"] == "estimate" else e["status"]
        net.add_edge(s, c, color=color, width=width, arrows="to",
                     title=(f"{G.nodes[s]['name']} → {G.nodes[c]['name']}\n"
                            f"Dependency weight: {e['weight']:.2f} ({tag})\n{e['basis']}\n"
                            f"Source: {e['source']} [{e['source_date']}]"),
                     origColor=color, origWidth=width)

    net.set_options("""
    {
      "physics": {"enabled": false},
      "interaction": {"hover": true, "navigationButtons": true, "zoomView": true,
                      "dragView": true, "dragNodes": false, "tooltipDelay": 120},
      "edges": {"smooth": {"enabled": true, "type": "curvedCW", "roundness": 0.12},
                "arrows": {"to": {"enabled": true, "scaleFactor": 0.45}}},
      "nodes": {"shapeProperties": {"borderRadius": 6}, "scaling": {"label": {"drawThreshold": 1}}}
    }""")
    html = net.generate_html()
    return html.replace("</body>", _HOVER_JS + "</body>")


_HOVER_JS = """
<script>
(function () {
  function ready() {
    if (typeof network === "undefined" || typeof nodes === "undefined") { setTimeout(ready, 100); return; }
    var allNodes = nodes.get({returnType: "Object"});
    var allEdges = edges.get({returnType: "Object"});
    network.on("hoverNode", function (p) {
      var id = p.node; if (String(id).indexOf("hdr_") === 0) return;
      var keep = new Set(network.getConnectedNodes(id)); keep.add(id);
      var nu = [];
      for (var k in allNodes) { if (allNodes[k].isHeader) continue; nu.push({id: k, opacity: keep.has(k) ? 1 : 0.15}); }
      nodes.update(nu);
      var eu = [];
      for (var k in allEdges) {
        var e = allEdges[k];
        if (e.to === id) eu.push({id: k, color: "%SUP%", width: Math.max(2.5, e.origWidth * 1.4)});
        else if (e.from === id) eu.push({id: k, color: "%CUS%", width: Math.max(2.5, e.origWidth * 1.4)});
        else eu.push({id: k, color: "rgba(200,200,200,0.05)", width: e.origWidth});
      }
      edges.update(eu);
    });
    network.on("blurNode", function () {
      nodes.update(Object.keys(allNodes).map(function (k) { return {id: k, opacity: 1}; }));
      edges.update(Object.keys(allEdges).map(function (k) {
        return {id: k, color: allEdges[k].origColor, width: allEdges[k].origWidth}; }));
    });
    network.fit({animation: false});
  }
  ready();
})();
</script>
""".replace("%SUP%", SUPPLIER_EDGE).replace("%CUS%", CUSTOMER_EDGE)
