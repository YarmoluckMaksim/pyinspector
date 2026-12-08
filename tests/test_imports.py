import ast

from pyinspector.imports import (
    build_import_graph,
    collect_imports,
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
