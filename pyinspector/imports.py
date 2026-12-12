"""Sestavení grafu importů mezi moduly projektu, hledání cyklů a jeho textové vykreslení."""

import ast
from pathlib import Path

from pyinspector.analyzer import EXCLUDED_DIRS


def collect_imports(tree: ast.AST) -> set[str]:
    """
    Zjistí názvy modulů nejvyšší úrovně importovaných v AST stromu.

    Z importu "a.b.c" se bere jen "a". Relativní importy bez názvu modulu
    (from . import x) se ignorují.

    Args:
        tree: AST strom analyzovaného souboru.

    Returns:
        Množina názvů importovaných modulů.
    """
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module is not None:
                imports.add(node.module.split(".")[0])
    return imports


def build_import_graph(project_path: str) -> dict[str, set[str]]:
    """
    Sestaví graf importů mezi moduly projektu.

    Uzly jsou názvy souborů bez přípony, hrana A -> B znamená,
    že modul A importuje modul B.

    Args:
        project_path: Cesta ke kořenovému adresáři projektu.

    Returns:
        Slovník, kde klíčem je název modulu a hodnotou množina
        modulů projektu, které importuje.
    """
    path = Path(project_path)
    files = [
        f for f in sorted(path.rglob("*.py"))
        if not any(excluded in f.parts for excluded in EXCLUDED_DIRS)
    ]
    project_modules = {f.stem for f in files}

    graph: dict[str, set[str]] = {}
    for file in files:
        name = file.stem
        try:
            tree = ast.parse(file.read_text(encoding="utf-8"), filename=str(file))
        # Nečitelný soubor nemá zastavit stavbu grafu; přidáme ho jako uzel
        # bez hran. Chybu samotnou už hlásí Analyzer jako SYNTAX_ERROR.
        except (SyntaxError, UnicodeDecodeError, OSError):
            graph.setdefault(name, set())
            continue
        # Průnik s moduly projektu odfiltruje standardní knihovnu a cizí
        # balíčky (os, ast, pytest...), v grafu zůstanou jen lokální moduly.
        local = collect_imports(tree) & project_modules
        local.discard(name)
        graph.setdefault(name, set()).update(local)
    return graph


def find_cycles(graph: dict[str, set[str]]) -> list[list[str]]:
    """
    Najde cyklické importy v grafu.

    Args:
        graph: Graf importů ve tvaru z build_import_graph().

    Returns:
        Seznam cyklů; každý cyklus je seznam modulů, který končí
        stejným modulem, jakým začíná (např. ["a", "b", "a"]).
    """
    cycles: list[list[str]] = []
    visited: set[str] = set()
    path: list[str] = []

    def walk(node: str) -> None:
        """
        Projde graf do hloubky (DFS) z uzlu node.

        Args:
            node: Uzel, ze kterého se pokračuje.
        """
        # path je aktuální cesta od kořene DFS. Narazíme-li na souseda, který
        # už na cestě je, máme zpětnou hranu, tedy cyklus: úsek cesty od
        # tohoto souseda po aktuální uzel.
        path.append(node)
        for neighbor in sorted(graph.get(node, set())):
            if neighbor in path:
                start = path.index(neighbor)
                cycles.append(path[start:] + [neighbor])
            elif neighbor not in visited:
                walk(neighbor)
        path.pop()
        # Uzel je plně prozkoumaný, z dalších kořenů už do něj nevstupujeme,
        # aby se stejný cyklus nehlásil vícekrát.
        visited.add(node)

    for node in sorted(graph):
        if node not in visited:
            walk(node)
    return cycles


def format_import_tree(graph: dict[str, set[str]]) -> str:
    """
    Vykreslí graf importů jako textový strom.

    Kořeny jsou moduly, které nikdo neimportuje. Pokud jsou všechny moduly
    součástí cyklu, nemá graf žádný kořen a výsledek je prázdný řetězec.

    Args:
        graph: Graf importů ve tvaru z build_import_graph().

    Returns:
        Víceřádkový řetězec se stromem importů.
    """
    lines: list[str] = []

    imported: set[str] = set()
    for deps in graph.values():
        imported |= deps
    roots = sorted(set(graph) - imported)

    def draw(node: str, prefix: str, path: set[str]) -> None:
        """
        Přidá do lines potomky uzlu node s odsazením podle prefix.

        Args:
            node: Uzel, jehož potomci se vykreslují.
            prefix: Odsazení a svislé čáry pro aktuální úroveň.
            path: Uzly na cestě od kořene; do nich se znovu nesestupuje,
                aby cyklus nezpůsobil nekonečnou rekurzi.
        """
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
