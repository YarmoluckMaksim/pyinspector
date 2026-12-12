"""Samostatný HTML report: statistiky, filtrovatelná tabulka nálezů a SVG graf importů."""

from collections import deque
from html import escape

from pyinspector.models import Finding, Stats
from pyinspector.report import SERIOUS


# Rozměry pro vykreslení grafu importů (v pixelech).
NODE_HEIGHT = 32
CHAR_WIDTH = 8
NODE_PADDING = 24
H_GAP = 40
V_GAP = 70
MARGIN = 20

CSS = """
* { box-sizing: border-box; }
body { margin: 0; padding: 32px; background: #f6f7f9; color: #1f2328;
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
main { max-width: 1100px; margin: 0 auto; }
h1 { margin: 0 0 4px; font-size: 28px; }
h2 { margin: 32px 0 12px; font-size: 20px; }
code, .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.project { color: #59636e; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-top: 24px; }
.card { background: #fff; border: 1px solid #d1d9e0; border-radius: 8px; padding: 16px; }
.card .label { color: #59636e; font-size: 13px; text-transform: uppercase; letter-spacing: .04em; }
.card .value { font-size: 28px; font-weight: 600; margin-top: 4px; }
.card.bad .value { color: #cf222e; }
.filters { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
.filters button { font: inherit; font-size: 13px; padding: 4px 12px; border-radius: 999px;
  border: 1px solid #d1d9e0; background: #fff; cursor: pointer; }
.filters button.active { background: #1f2328; border-color: #1f2328; color: #fff; }
table { width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #d1d9e0;
  border-radius: 8px; overflow: hidden; }
th, td { text-align: left; padding: 8px 12px; border-bottom: 1px solid #eef1f4; vertical-align: top; }
th { background: #f6f8fa; font-size: 13px; color: #59636e; }
td.loc { white-space: nowrap; font-size: 13px; }
.badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: 600; }
.badge.serious { background: #ffebe9; color: #cf222e; }
.badge.warning { background: #fff8c5; color: #7d4e00; }
.empty { background: #fff; border: 1px solid #d1d9e0; border-radius: 8px; padding: 16px; color: #1a7f37; }
.graph { background: #fff; border: 1px solid #d1d9e0; border-radius: 8px; padding: 12px; overflow-x: auto; }
.graph rect { fill: #f6f8fa; stroke: #8c959f; }
.graph text { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 13px; fill: #1f2328; }
.graph path { fill: none; stroke: #8c959f; stroke-width: 1.5; }
.graph .cycle rect { fill: #ffebe9; stroke: #cf222e; }
.graph .cycle text { fill: #cf222e; }
.graph path.cycle { stroke: #cf222e; }
ul.cycles { margin: 12px 0 0; padding-left: 20px; color: #cf222e; }
.ok { color: #1a7f37; margin-top: 12px; }
"""

# Filtr skrývá řádky tabulky, jejichž data-code neodpovídá vybranému tlačítku.
JS = """
document.querySelectorAll('.filters button').forEach(function (btn) {
  btn.addEventListener('click', function () {
    var code = btn.dataset.code;
    document.querySelectorAll('.filters button').forEach(function (b) {
      b.classList.toggle('active', b === btn);
    });
    document.querySelectorAll('tr[data-code]').forEach(function (row) {
      row.hidden = code !== '*' && row.dataset.code !== code;
    });
  });
});
"""


def _stat_cards(stats: Stats, issues: int) -> str:
    """
    Vytvoří HTML karty se statistikami projektu.

    Args:
        stats: Statistiky projektu.
        issues: Celkový počet nálezů.

    Returns:
        HTML fragment s kartami.
    """
    items = [
        ("Files", stats.files, False),
        ("Functions", stats.functions, False),
        ("Classes", stats.classes, False),
        ("Imports", stats.imports, False),
        ("Syntax errors", stats.syntax_errors, stats.syntax_errors > 0),
        ("Issues", issues, issues > 0),
    ]
    cards = [
        f'<div class="card{" bad" if bad else ""}">'
        f'<div class="label">{label}</div><div class="value">{value}</div></div>'
        for label, value, bad in items
    ]
    return '<section class="cards">' + "".join(cards) + "</section>"


def _findings_section(findings: list[Finding]) -> str:
    """
    Vytvoří filtrovací tlačítka a tabulku nálezů.

    Args:
        findings: Seznam nálezů.

    Returns:
        HTML fragment s nálezy, nebo hlášku "No issues found", je-li seznam prázdný.
    """
    if not findings:
        return '<div class="empty">No issues found</div>'

    sorted_findings = sorted(findings, key=lambda f: (f.file, f.line))
    codes = sorted({f.code for f in findings})
    buttons = ['<button class="active" data-code="*">All</button>']
    buttons += [f'<button data-code="{escape(c)}">{escape(c)}</button>' for c in codes]

    rows: list[str] = []
    for f in sorted_findings:
        kind = "serious" if f.code in SERIOUS else "warning"
        rows.append(
            f'<tr data-code="{escape(f.code)}">'
            f'<td class="loc mono">{escape(f.file)}:{f.line}</td>'
            f'<td><span class="badge {kind}">{escape(f.code)}</span></td>'
            f"<td>{escape(f.message)}</td></tr>"
        )
    return (
        '<div class="filters">' + "".join(buttons) + "</div>"
        "<table><thead><tr><th>Location</th><th>Rule</th><th>Message</th></tr></thead>"
        "<tbody>" + "".join(rows) + "</tbody></table>"
    )


def _layers(graph: dict[str, set[str]]) -> list[list[str]]:
    """
    Rozdělí moduly grafu do vrstev pro vykreslení shora dolů.

    První vrstvu tvoří moduly, které nikdo neimportuje; další vrstvy vzniknou
    průchodem do šířky (BFS), takže modul leží ve vrstvě podle nejkratší
    vzdálenosti od některého kořene. Moduly, na které se z kořenů nedá dojít
    (typicky moduly jen v cyklu), se přidají do poslední vrstvy.

    Args:
        graph: Graf importů ve tvaru z build_import_graph().

    Returns:
        Seznam vrstev; každá vrstva je seřazený seznam názvů modulů.
    """
    # Uzly mohou být i jen v hodnotách (cíle hran), proto je sjednotíme.
    imported: set[str] = set().union(*graph.values())
    nodes: set[str] = set(graph) | imported

    depth: dict[str, int] = {}
    queue: deque[str] = deque()
    for root in sorted(nodes - imported):
        depth[root] = 0
        queue.append(root)
    while queue:
        node = queue.popleft()
        for child in sorted(graph.get(node, set())):
            if child not in depth:
                depth[child] = depth[node] + 1
                queue.append(child)

    layer_count = max(depth.values(), default=-1) + 1
    layers: list[list[str]] = [[] for _ in range(layer_count)]
    for node, d in depth.items():
        layers[d].append(node)

    unreached = sorted(nodes - set(depth))
    if unreached:
        # Nedosažitelné uzly (jen v cyklu) dostanou vlastní poslední vrstvu;
        # bez kořenů (celý graf je cyklus) tvoří jedinou vrstvu.
        layers.append(unreached)
    return [sorted(layer) for layer in layers if layer]


def _import_graph_svg(graph: dict[str, set[str]], cycles: list[list[str]]) -> str:
    """
    Vykreslí graf importů jako inline SVG.

    Uzly jsou obdélníky s názvem modulu, hrany šipky od importujícího modulu
    k importovanému. Uzly a hrany, které jsou součástí cyklu, mají třídu "cycle".

    Args:
        graph: Graf importů ve tvaru z build_import_graph().
        cycles: Cykly ve tvaru z find_cycles().

    Returns:
        HTML fragment s elementem <svg>, nebo hláška, pokud je graf prázdný.
    """
    layers = _layers(graph)
    if not layers:
        return "<p>No modules found.</p>"

    cycle_nodes: set[str] = {node for cycle in cycles for node in cycle}
    # Cyklus ["a", "b", "a"] obsahuje hrany a->b a b->a: dvojice sousedů.
    cycle_edges: set[tuple[str, str]] = {
        (cycle[i], cycle[i + 1]) for cycle in cycles for i in range(len(cycle) - 1)
    }

    # Šířka uzlu podle délky názvu; vrstvy se vycentrují vůči nejširší.
    widths = {n: len(n) * CHAR_WIDTH + NODE_PADDING for layer in layers for n in layer}
    row_widths = [sum(widths[n] for n in layer) + H_GAP * (len(layer) - 1) for layer in layers]
    total_width = max(row_widths) + 2 * MARGIN
    total_height = len(layers) * NODE_HEIGHT + (len(layers) - 1) * V_GAP + 2 * MARGIN

    # Pozice uzlu: (x levého okraje, y horního okraje, index vrstvy).
    pos: dict[str, tuple[float, float, int]] = {}
    for index, layer in enumerate(layers):
        x = (total_width - row_widths[index]) / 2
        y = MARGIN + index * (NODE_HEIGHT + V_GAP)
        for node in layer:
            pos[node] = (x, y, index)
            x += widths[node] + H_GAP

    edges: list[str] = []
    for source in sorted(graph):
        for target in sorted(graph[source]):
            sx, sy, sl = pos[source]
            tx, ty, tl = pos[target]
            scx = sx + widths[source] / 2
            tcx = tx + widths[target] / 2
            if tl > sl:
                # Hrana dolů: ze spodku zdroje do vršku cíle.
                d = (f"M {scx} {sy + NODE_HEIGHT} C {scx} {sy + NODE_HEIGHT + V_GAP / 2} "
                     f"{tcx} {ty - V_GAP / 2} {tcx} {ty}")
            elif tl < sl:
                # Zpětná hrana nahoru (obvykle v cyklu): mírně posunutá do
                # strany, aby se nepřekryla s hranou opačného směru.
                scx += 8
                tcx += 8
                d = (f"M {scx} {sy} C {scx} {sy - V_GAP / 2} "
                     f"{tcx} {ty + NODE_HEIGHT + V_GAP / 2} {tcx} {ty + NODE_HEIGHT}")
            else:
                # Hrana v rámci jedné vrstvy: oblouk pod uzly; směr určuje,
                # zda jde doleva či doprava, takže se opačné hrany liší výškou.
                bottom = sy + NODE_HEIGHT
                bend = V_GAP * (0.5 if tcx > scx else 0.8)
                d = f"M {scx} {bottom} Q {(scx + tcx) / 2} {bottom + bend} {tcx} {bottom}"
            in_cycle = (source, target) in cycle_edges
            cls = ' class="cycle"' if in_cycle else ""
            marker = "arrow-red" if in_cycle else "arrow"
            edges.append(f'<path{cls} d="{d}" marker-end="url(#{marker})"/>')

    nodes: list[str] = []
    for node, (x, y, _) in sorted(pos.items()):
        cls = "node cycle" if node in cycle_nodes else "node"
        nodes.append(
            f'<g class="{cls}" data-module="{escape(node)}">'
            f'<rect x="{x}" y="{y}" width="{widths[node]}" height="{NODE_HEIGHT}" rx="6"/>'
            f'<text x="{x + widths[node] / 2}" y="{y + NODE_HEIGHT / 2}" '
            f'text-anchor="middle" dominant-baseline="central">{escape(node)}</text></g>'
        )

    defs = (
        "<defs>"
        '<marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" '
        'style="fill:#8c959f;stroke:none"/></marker>'
        '<marker id="arrow-red" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" '
        'style="fill:#cf222e;stroke:none"/></marker>'
        "</defs>"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_width}" height="{total_height}" '
        f'viewBox="0 0 {total_width} {total_height}" role="img" aria-label="Import graph">'
        + defs + "".join(edges) + "".join(nodes) + "</svg>"
    )


def _cycles_section(cycles: list[list[str]]) -> str:
    """
    Vytvoří seznam kruhových závislostí.

    Args:
        cycles: Cykly ve tvaru z find_cycles().

    Returns:
        HTML seznam cyklů ve tvaru "a → b → a", nebo hláška "No circular imports".
    """
    if not cycles:
        return '<p class="ok">No circular imports</p>'
    items = [
        '<li class="mono">' + " → ".join(escape(m) for m in cycle) + "</li>"
        for cycle in cycles
    ]
    return '<ul class="cycles">' + "".join(items) + "</ul>"


def format_html_report(
    findings: list[Finding],
    stats: Stats,
    graph: dict[str, set[str]],
    cycles: list[list[str]],
    project: str,
) -> str:
    """
    Sestaví samostatný HTML report (CSS i JS inline, bez externích závislostí).

    Všechny texty pocházející z analyzovaného kódu (cesty, zprávy, názvy
    modulů) se escapují přes html.escape.

    Args:
        findings: Seznam nálezů.
        stats: Statistiky projektu.
        graph: Graf importů ve tvaru z build_import_graph().
        cycles: Cykly ve tvaru z find_cycles().
        project: Cesta k analyzovanému projektu, zobrazí se v hlavičce.

    Returns:
        Kompletní HTML dokument jako řetězec.
    """
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>PyInspector report</title>"
        f"<style>{CSS}</style></head><body><main>"
        "<h1>PyInspector report</h1>"
        f'<div class="project mono">{escape(project)}</div>'
        + _stat_cards(stats, len(findings))
        + "<h2>Issues</h2>"
        + _findings_section(findings)
        + '<h2>Import graph</h2><div class="graph">'
        + _import_graph_svg(graph, cycles)
        + _cycles_section(cycles)
        + "</div>"
        f"</main><script>{JS}</script></body></html>\n"
    )
