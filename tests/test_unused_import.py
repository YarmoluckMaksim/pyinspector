from pyinspector.rules.unused_import import UnusedImport


def test_reports_unused_import(parse_tree, make_context):
    # Import os should be reported while math should remain valid.

    tree = parse_tree("""\
        import os
        import math

        print(math.sqrt(16))
    """)

    findings = UnusedImport().check(tree, make_context())

    assert len(findings) == 1
    assert findings[0].code == "UNUSED_IMPORT"
    assert findings[0].line == 1
    assert "os" in findings[0].message


def test_reports_unused_import_from(parse_tree, make_context):
    # Each unused name in a from-import can produce a separate finding.

    tree = parse_tree("""\
        from collections import Counter, defaultdict

        count = Counter()
    """)

    findings = UnusedImport().check(tree, make_context())

    assert len(findings) == 1
    assert findings[0].line == 1
    assert "defaultdict" in findings[0].message


def test_does_not_report_used_alias(parse_tree, make_context):
    # Aliases must be compared using their local name, such as pl for pathlib.

    tree = parse_tree("""\
        import pathlib as pl

        path = pl.Path('.')
    """)

    findings = UnusedImport().check(tree, make_context())

    assert findings == []


def test_ignores_star_import(parse_tree, make_context):
    # Star imports cannot be analyzed safely by this basic name comparison.

    tree = parse_tree("""\
        from math import *

        value = sqrt(16)
    """)

    findings = UnusedImport().check(tree, make_context())

    assert findings == []


def test_ignores_future_imports(parse_tree, make_context):
    # from __future__ imports change compiler behaviour and are never "used".

    tree = parse_tree("""\
        from __future__ import annotations, division
        import os
    """)

    findings = UnusedImport().check(tree, make_context())

    assert [f.message for f in findings] == ["Import 'os' is not used."]
