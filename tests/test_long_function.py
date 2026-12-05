from pyinspector.rules.long_function import LongFunction


def test_reports_function_over_line_limit(parse_tree, make_context):
    # Blank lines and comments are included because the rule uses source line numbers.

    tree = parse_tree("""\
        def example():
            first = 1

            # comment
            return first
    """)

    findings = list(LongFunction().check(tree, make_context(max_function_length=3)))

    assert len(findings) == 1
    assert findings[0].code == "LONG_FUNCTION"
    assert findings[0].line == 1
    assert "5 lines" in findings[0].message


def test_does_not_report_function_at_line_limit(parse_tree, make_context):
    # A function exactly at the limit must not produce a finding.

    tree = parse_tree("""\
        def example():
            return 1
    """)

    findings = list(LongFunction().check(tree, make_context(max_function_length=2)))

    assert findings == []


def test_supports_async_functions(parse_tree, make_context):
    # The length calculation applies equally to async function definitions.

    tree = parse_tree("""\
        async def fetch():
            first = await load()
            second = await load()
            return first, second
    """)

    findings = list(LongFunction().check(tree, make_context(max_function_length=3)))

    assert len(findings) == 1
    assert "4 lines" in findings[0].message


def test_counts_nested_functions_separately(parse_tree, make_context):
    # The outer and inner functions are both valid AST function nodes.

    tree = parse_tree("""\
        def outer():
            def inner():
                return 1
            return inner
    """)

    findings = list(LongFunction().check(tree, make_context(max_function_length=3)))

    assert len(findings) == 1
    assert "outer" in findings[0].message
    assert "4 lines" in findings[0].message
