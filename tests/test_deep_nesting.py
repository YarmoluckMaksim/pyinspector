from pyinspector.rules.deep_nesting import DeepNesting


def test_reports_code_deeper_than_limit(parse_tree, make_context):
    # The rule should report nested if, for, and while blocks beyond the limit.

    tree = parse_tree(
        "def example(items):\n"
        "    if items:\n"
        "        for item in items:\n"
        "            if item:\n"
        "                while item:\n"
        "                    break\n"
    )

    findings = DeepNesting().check(tree, make_context(max_nesting=2))

    assert len(findings) == 2
    assert all(finding.code == "DEEP_NESTING" for finding in findings)
    assert [finding.line for finding in findings] == [4, 5]


def test_does_not_report_nesting_at_limit(parse_tree, make_context):
    # Nested code exactly at the configured depth must be accepted.

    tree = parse_tree(
        "def example(items):\n"
        "    if items:\n"
        "        for item in items:\n"
        "            pass\n"
    )

    findings = DeepNesting().check(tree, make_context(max_nesting=2))

    assert findings == []


def test_counts_try_and_async_for(parse_tree, make_context):
    # Try and async-for blocks are part of the nesting calculation.

    tree = parse_tree(
        "async def example(items):\n"
        "    try:\n"
        "        async for item in items:\n"
        "            pass\n"
        "    except Exception:\n"
        "        pass\n"
    )

    findings = DeepNesting().check(tree, make_context(max_nesting=1))

    assert len(findings) == 1
    assert findings[0].line == 3
