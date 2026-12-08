import ast
from pathlib import Path

from pyinspector.analyzer import EXCLUDED_DIRS


def collect_imports(tree) -> set[str]:
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module is not None:
                imports.add(node.module.split(".")[0])
    return imports


def build_import_graph(project_path: str) -> dict[str, set[str]]:
    path = Path(project_path)
    files = [
        f for f in sorted(path.rglob("*.py"))
        if not any(excluded in f.parts for excluded in EXCLUDED_DIRS)
    ]
    project_modules = {f.stem for f in files}

    graph = {}
    for file in files:
        name = file.stem
        try:
            tree = ast.parse(file.read_text(encoding="utf-8"), filename=str(file))
        except (SyntaxError, UnicodeDecodeError, OSError):
            graph.setdefault(name, set())
            continue
        local = collect_imports(tree) & project_modules
        local.discard(name)
        graph.setdefault(name, set()).update(local)
    return graph


def find_cycles(graph: dict[str, set[str]]) -> list[list[str]]:
    cycles = []
    visited = set()
    path = []

    def walk(node):
        path.append(node)
        for neighbor in sorted(graph.get(node, set())):
            if neighbor in path:
                start = path.index(neighbor)
                cycles.append(path[start:] + [neighbor])
            elif neighbor not in visited:
                walk(neighbor)
        path.pop()
        visited.add(node)

    for node in sorted(graph):
        if node not in visited:
            walk(node)
    return cycles


def format_import_tree(graph: dict[str, set[str]]) -> str:
    lines = []

    imported = set()
    for deps in graph.values():
        imported |= deps
    roots = sorted(set(graph) - imported)

    def draw(node, prefix, path):
        children = sorted(graph.get(node, set()))
        for i, child in enumerate(children):
            is_last = i == len(children) - 1
            lines.append(prefix + "+-- " + child)
            if child not in path:
                next_prefix = prefix + ("      " if is_last else "|     ")
                draw(child, next_prefix, path | {child})

    for root in roots:
        lines.append(root)
        draw(root, "  ", {root})
    return "\n".join(lines)
