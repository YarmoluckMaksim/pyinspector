"""Sestavení grafu importů mezi moduly projektu, hledání cyklů a jeho textové vykreslení."""

import ast
from pathlib import Path

from pyinspector.models import Finding


EXCLUDED_DIRS: set[str] = {"venv", ".venv", ".git", "__pycache__"}


def collect_imports(tree: ast.AST) -> set[str]:
    """
    Zjistí názvy modulů nejvyšší úrovně importovaných v AST stromu.

    Z importu "a.b.c" se bere jen "a". Relativní importy (from . import x,
    from .models import y) se ignorují vždy.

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
            # level > 0 znamená relativní import; ty zatím neřešíme vůbec,
            # aby se "from .models import X" nepletlo s modulem models jinde.
            if node.level == 0 and node.module is not None:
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
        if not any(excluded in f.relative_to(path).parts for excluded in EXCLUDED_DIRS)
    ]
    project_modules = {f.stem for f in files}

    graph: dict[str, set[str]] = {}
    for file in files:
        name = file.stem
        try:
            tree = ast.parse(file.read_bytes(), filename=str(file))
        # Nečitelný soubor nemá zastavit stavbu grafu; přidáme ho jako uzel
        # bez hran. Chybu samotnou už hlásí Analyzer jako SYNTAX_ERROR.
        except (SyntaxError, UnicodeDecodeError, OSError, RecursionError, MemoryError, ValueError):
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

    Kořeny jsou moduly, které nikdo neimportuje. Modul, který už byl jednou
    rozvinut, se při dalším výskytu vypíše jako "+-- name (*)" a jeho
    potomci se neopakují (jinak by sdílené závislosti zvětšovaly výstup
    exponenciálně). Moduly nedosažitelné z kořenů (komponenty tvořené jen
    cyklem) se vypíšou po kořenech jako další stromy.

    Args:
        graph: Graf importů ve tvaru z build_import_graph().

    Returns:
        Víceřádkový řetězec se stromem importů, nebo "(no modules)",
        je-li graf prázdný.
    """
    if not graph:
        return "(no modules)"

    lines: list[str] = []
    # Uzly, jejichž potomci už byli vypsáni.
    expanded: set[str] = set()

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
        expanded.add(node)
        children = sorted(graph.get(node, set()))
        for i, child in enumerate(children):
            is_last = i == len(children) - 1
            if child in path:
                # Zpětná hrana (cyklus): jen jméno, dál nesestupujeme.
                lines.append(prefix + "+-- " + child)
            elif child in expanded:
                # Už vypsaný podstrom neopakujeme.
                lines.append(prefix + "+-- " + child + " (*)")
            else:
                lines.append(prefix + "+-- " + child)
                next_prefix = prefix + ("      " if is_last else "|     ")
                draw(child, next_prefix, path | {child})

    for root in roots:
        lines.append(root)
        draw(root, "  ", {root})
    # Komponenty tvořené jen cyklem nemají kořen; začneme od jejich
    # nejmenšího dosud nevypsaného uzlu (v abecedním pořadí).
    for node in sorted(graph):
        if node not in expanded:
            lines.append(node)
            draw(node, "  ", {node})
    return "\n".join(lines)


def cycle_findings(graph: dict[str, set[str]]) -> list[Finding]:
    """Převede nalezené kruhové importy na běžné nálezy projektu."""
    findings: list[Finding] = []

    for cycle in find_cycles(graph):
        source = cycle[0]
        cycle_text = " -> ".join(cycle)
        findings.append(Finding(
            file=f"{source}.py",
            line=1,
            code="CIRCULAR_IMPORT",
            message=f"Circular import: {cycle_text}",
        ))

    return findings
