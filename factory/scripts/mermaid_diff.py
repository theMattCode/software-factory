"""Vorher/Nachher-Diff für Mermaid-Diagramme.

flowchart/graph: ein farbiges Diff-Diagramm (grün neu, gelb geändert, rot gestrichelt entfernt).
Andere Diagrammtypen: Vorher und Nachher nebeneinander.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

BLOCK_RE = re.compile(r"```mermaid\s*\n(.*?)```", re.S)
NODE_RE = re.compile(
    r"^\s*([A-Za-z0-9_]+)\s*"
    r"(\[\[.*?\]\]|\[\(.*?\)\]|\(\(.*?\)\)|\(\[.*?\]\)|\[.*?\]|\(.*?\)|\{\{.*?\}\}|\{.*?\}|>.*?\])?\s*$"
)
ARROW_RE = re.compile(r"\s*(-\.->|==>|-->|---|-\.-)\s*(?:\|([^|]*)\|)?\s*")
SKIP = ("classDef", "class ", "style ", "linkStyle", "click ", "%%", "direction ")

CLASS_DEFS = [
    "classDef neu fill:#EAF3DE,stroke:#3B6D11,color:#173404",
    "classDef geaendert fill:#FAEEDA,stroke:#854F0B,color:#412402",
    "classDef entfernt fill:#FCEBEB,stroke:#A32D2D,color:#501313,stroke-dasharray:5 5",
]


@dataclass
class Graph:
    header: str = "flowchart TB"
    nodes: dict = field(default_factory=dict)   # id -> (shape-Text, Label)
    edges: dict = field(default_factory=dict)   # (a, b) -> (Pfeil, Label)
    order: list = field(default_factory=list)


def extract_blocks(markdown: str) -> list[str]:
    return [b.strip() for b in BLOCK_RE.findall(markdown or "")]


def diagram_type(block: str) -> str:
    first = block.strip().splitlines()[0].strip() if block.strip() else ""
    return first.split()[0] if first else ""


def _label(shape: str | None, node_id: str) -> str:
    if not shape:
        return node_id
    inner = re.sub(r"^[\[\(\{>]+|[\]\)\}]+$", "", shape).strip().strip('"')
    return inner or node_id


def _parse_node(expr: str, g: Graph) -> str | None:
    expr = expr.strip().rstrip(";")
    if not expr:
        return None
    m = NODE_RE.match(expr)
    if not m:
        return None
    node_id, shape = m.group(1), m.group(2)
    if node_id in ("end", "subgraph"):
        return None
    if node_id not in g.nodes or shape:
        g.nodes[node_id] = (shape or f"[{node_id}]", _label(shape, node_id))
    if node_id not in g.order:
        g.order.append(node_id)
    return node_id


def parse(block: str) -> Graph:
    g = Graph()
    lines = block.strip().splitlines()
    if lines:
        g.header = lines[0].strip()
    for raw in lines[1:]:
        line = raw.strip()
        if not line or line.startswith(SKIP) or line == "end" or line.startswith("subgraph"):
            continue
        parts = ARROW_RE.split(line)
        # parts: node, arrow, label, node, arrow, label, node ...
        prev = _parse_node(parts[0], g)
        i = 1
        while i + 2 < len(parts):
            arrow, label = parts[i], parts[i + 1] or ""
            target = _parse_node(parts[i + 2], g)
            if prev and target:
                g.edges[(prev, target)] = (arrow, label.strip())
            prev = target
            i += 3
    return g


def diff_flowchart(old: str, new: str) -> tuple[str, dict]:
    a, b = parse(old), parse(new)
    added = [n for n in b.order if n not in a.nodes]
    removed = [n for n in a.order if n not in b.nodes]
    changed = [n for n in b.order if n in a.nodes and a.nodes[n][1] != b.nodes[n][1]]

    out = [b.header]
    edge_lines, edge_kind = [], []
    for n in b.order:
        out.append(f"  {n}{b.nodes[n][0]}")
    for n in removed:
        out.append(f"  {n}{a.nodes[n][0]}")
    for (x, y), (arrow, label) in b.edges.items():
        lbl = f"|{label}|" if label else ""
        edge_lines.append(f"  {x} {arrow}{lbl} {y}")
        edge_kind.append("neu" if (x, y) not in a.edges else "gleich")
    for (x, y), (arrow, label) in a.edges.items():
        if (x, y) not in b.edges:
            lbl = f"|{label}|" if label else ""
            edge_lines.append(f"  {x} -.->{lbl} {y}")
            edge_kind.append("entfernt")
    out += edge_lines
    out += [f"  {c}" for c in CLASS_DEFS]
    if added:
        out.append(f"  class {','.join(added)} neu")
    if changed:
        out.append(f"  class {','.join(changed)} geaendert")
    if removed:
        out.append(f"  class {','.join(removed)} entfernt")
    for i, kind in enumerate(edge_kind):
        if kind == "neu":
            out.append(f"  linkStyle {i} stroke:#3B6D11,stroke-width:2px")
        elif kind == "entfernt":
            out.append(f"  linkStyle {i} stroke:#A32D2D,stroke-dasharray:5 5")

    stats = {
        "neu": len(added), "geaendert": len(changed), "entfernt": len(removed),
        "kanten_neu": edge_kind.count("neu"), "kanten_entfernt": edge_kind.count("entfernt"),
    }
    return "\n".join(out), stats


def diff_markdown(old_md: str | None, new_md: str | None) -> list[dict]:
    """Vergleicht alle Mermaid-Blöcke zweier Markdown-Versionen (paarweise nach Position)."""
    old_blocks, new_blocks = extract_blocks(old_md or ""), extract_blocks(new_md or "")
    result = []
    for i in range(max(len(old_blocks), len(new_blocks))):
        o = old_blocks[i] if i < len(old_blocks) else ""
        n = new_blocks[i] if i < len(new_blocks) else ""
        if o == n:
            continue
        kind_o, kind_n = diagram_type(o), diagram_type(n)
        if o and n and kind_o == kind_n and kind_n in ("flowchart", "graph"):
            diagram, stats = diff_flowchart(o, n)
            result.append({"index": i, "mode": "diff", "diagram": diagram, "stats": stats})
        else:
            result.append({"index": i, "mode": "side_by_side", "old": o, "new": n})
    return result
