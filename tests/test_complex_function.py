from pyinspector.rules.complex_function import ComplexFunction


def test_reports_complex_function(parse_tree, make_context):
    # The rule should report a function with complexity above the limit.

    tree = parse_tree("""\
        def example(items):
            if items:
                for item in items:
                    while item:
                        break
    """)

    findings = ComplexFunction().check(tree, make_context(max_complexity=3))

    assert len(findings) == 1
    assert findings[0].code == "COMPLEX_FUNCTION"
    assert findings[0].line == 1
    assert "complexity 4" in findings[0].message


def test_does_not_report_function_at_complexity_limit(parse_tree, make_context):
    # Starting complexity is 1 and one if adds one complexity point.

    tree = parse_tree("""\
        def example(value):
            if value:
                return True
            return False
    """)

    findings = ComplexFunction().check(tree, make_context(max_complexity=2))

    assert findings == []


def test_counts_boolean_operations(parse_tree, make_context):
    # A BoolOp contributes len(values) - 1 complexity points plus its surrounding if.

    tree = parse_tree("""\
        def example(a, b, c):
            if a and b and c:
                return True
    """)

    findings = ComplexFunction().check(tree, make_context(max_complexity=3))

    assert len(findings) == 1
    assert "complexity 4" in findings[0].message


def test_counts_try_and_async_for(parse_tree, make_context):
    # Try blocks and async-for loops both add complexity points.

    tree = parse_tree("""\
        async def example(items):
            try:
                async for item in items:
                    pass
            except Exception:
                pass
    """)

    findings = ComplexFunction().check(tree, make_context(max_complexity=2))

    assert len(findings) == 1
    assert "complexity 3" in findings[0].message
