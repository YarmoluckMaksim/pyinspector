import ast

from pyinspector.imports import (
    build_import_graph,
    collect_imports,
    cycle_findings,
    find_cycles,
    format_import_tree,
)


def make_project(root, files):
    # Create a small fake project: {"main.py": "import users", ...}
    for name, source in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
    return root


def test_collect_imports_takes_top_level_names():
    tree = ast.parse(
        "import os, users\n"
        "from database import connect\n"
        "import os.path\n"
        "from . import x\n"
    )
    assert collect_imports(tree) == {"os", "users", "database"}


def test_graph_contains_only_project_modules(tmp_path):
    make_project(tmp_path, {
        "main.py": "import database\nimport users\nimport utils\n",
        "database.py": "import sqlite3\n",
        "users.py": "import database\nimport os\n",
        "utils.py": "import math\n",
    })

    graph = build_import_graph(str(tmp_path))

    assert graph == {
        "main": {"database", "users", "utils"},
        "database": set(),
        "users": {"database"},
        "utils": set(),
    }


def test_graph_skips_excluded_dirs(tmp_path):
    make_project(tmp_path, {
        "main.py": "import helper\n",
        "venv/helper.py": "import main\n",
    })

    graph = build_import_graph(str(tmp_path))

    assert "helper" not in graph
    assert graph["main"] == set()


def test_graph_survives_syntax_error(tmp_path):
    make_project(tmp_path, {
        "main.py": "import broken\n",
        "broken.py": "def broken(:\n",
    })

    graph = build_import_graph(str(tmp_path))

    assert graph["main"] == {"broken"}
    assert graph["broken"] == set()
    # The tree must not crash on a module whose file could not be parsed.
    assert "+-- broken" in format_import_tree(graph)


def test_no_cycles():
    graph = {"main": {"users"}, "users": {"database"}, "database": set()}
    assert find_cycles(graph) == []


def test_detects_cycle():
    graph = {"a": {"b"}, "b": {"a"}}
    assert find_cycles(graph) == [["a", "b", "a"]]


def test_detects_longer_cycle():
    graph = {"a": {"b"}, "b": {"c"}, "c": {"a"}}
    assert find_cycles(graph) == [["a", "b", "c", "a"]]


def test_tree_starts_at_entry_point():
    graph = {
        "main": {"database", "users", "utils"},
        "users": {"database"},
        "database": set(),
        "utils": set(),
    }

    lines = format_import_tree(graph).splitlines()

    assert lines[0] == "main"
    assert sum("+-- database" in line for line in lines) == 2
    assert any("+-- users" in line for line in lines)
    assert any("+-- utils" in line for line in lines)


def test_tree_stops_on_cycle():
    graph = {"main": {"a"}, "a": {"b"}, "b": {"a"}}

    # Must finish (no infinite recursion) and show the cycle once.
    lines = format_import_tree(graph).splitlines()

    assert lines[0] == "main"
    assert len(lines) == 4


def test_collect_imports_skips_all_relative_imports():
    # Relative imports are skipped even when they name a module (level > 0).
    tree = ast.parse(
        "from . import x\n"
        "from .models import User\n"
        "from ..utils import helper\n"
        "from database import connect\n"
    )
    assert collect_imports(tree) == {"database"}


def test_graph_ignores_relative_import_of_project_module(tmp_path):
    make_project(tmp_path, {
        "pkg/db.py": "from .models import User\n",
        "pkg/models.py": "User = 1\n",
    })

    graph = build_import_graph(str(tmp_path))

    assert graph["db"] == set()


def test_graph_of_project_inside_venv_directory(tmp_path):
    # The project's own location must not be matched against EXCLUDED_DIRS.
    project = tmp_path / "venv" / "app"
    make_project(project, {"main.py": "import users\n", "users.py": ""})

    graph = build_import_graph(str(project))

    assert graph == {"main": {"users"}, "users": set()}


def test_graph_reads_bom_file(tmp_path):
    (tmp_path / "main.py").write_bytes(b"\xef\xbb\xbfimport users\n")
    (tmp_path / "users.py").write_text("", encoding="utf-8")

    graph = build_import_graph(str(tmp_path))

    assert graph["main"] == {"users"}


def test_tree_marks_already_expanded_module():
    # A shared dependency is expanded once and later shown as "name (*)".
    graph = {
        "main": {"a", "b"},
        "a": {"shared"},
        "b": {"shared"},
        "shared": {"leaf"},
        "leaf": set(),
    }

    lines = format_import_tree(graph).splitlines()

    assert sum(line.endswith("+-- leaf") for line in lines) == 1
    assert sum(line.endswith("+-- shared") for line in lines) == 1
    assert sum(line.endswith("+-- shared (*)") for line in lines) == 1


def test_tree_does_not_explode_on_diamond_chain():
    # Without memoization this graph would print about 2**18 lines.
    graph = {}
    for i in range(18):
        graph[f"m{i}"] = {f"l{i}", f"r{i}"}
        graph[f"l{i}"] = {f"m{i + 1}"}
        graph[f"r{i}"] = {f"m{i + 1}"}
    graph["m18"] = set()

    lines = format_import_tree(graph).splitlines()

    assert len(lines) < 100


def test_tree_lists_cycle_only_component():
    # Modules reachable only through a cycle must still appear in the tree.
    graph = {"main": set(), "a": {"b"}, "b": {"a"}}

    lines = format_import_tree(graph).splitlines()

    assert lines == ["main", "a", "  +-- b", "        +-- a"]


def test_tree_of_graph_that_is_one_cycle():
    graph = {"a": {"b"}, "b": {"a"}}

    lines = format_import_tree(graph).splitlines()

    assert lines[0] == "a"
    assert any("+-- b" in line for line in lines)


def test_tree_of_empty_graph():
    assert format_import_tree({}) == "(no modules)"


def test_cycle_findings_no_cycles():
    graph = {"main": {"users"}, "users": {"database"}, "database": set()}
    assert cycle_findings(graph) == []


def test_cycle_findings_detects_cycle():
    graph = {"a": {"b"}, "b": {"a"}}

    findings = cycle_findings(graph)

    assert len(findings) == 1
    assert findings[0].file == "a.py"
    assert findings[0].line == 1
    assert findings[0].code == "CIRCULAR_IMPORT"
    assert findings[0].message == "Circular import: a -> b -> a"


def test_cycle_findings_detects_longer_cycle():
    graph = {"a": {"b"}, "b": {"c"}, "c": {"a"}}

    findings = cycle_findings(graph)

    assert len(findings) == 1
    assert findings[0].code == "CIRCULAR_IMPORT"
    assert findings[0].message == "Circular import: a -> b -> c -> a"


def test_cycle_findings_multiple_cycles():
    graph = {"a": {"b", "c"}, "b": {"a"}, "c": {"a", "d"}, "d": {"e"}, "e": {"c"}}

    findings = cycle_findings(graph)

    assert {finding.code for finding in findings} == {"CIRCULAR_IMPORT"}
    assert len(findings) == 3


def test_cycle_findings_nested_cycles():
    graph = {"a": {"b"}, "b": {"c"}, "c": {"a", "d"}, "d": {"e"}, "e": {"f"}, "f": {"d"}}

    findings = cycle_findings(graph)

    assert {finding.code for finding in findings} == {"CIRCULAR_IMPORT"}
    assert len(findings) == 2
