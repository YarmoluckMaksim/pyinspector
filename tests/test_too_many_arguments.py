from pyinspector.rules.too_many_arguments import TooManyArguments


def test_reports_function_over_argument_limit(parse_tree, make_context):
    # The rule should report a function containing more than the allowed parameters.

    tree = parse_tree(
        """\
        def create_user(name, email, role, active, team, extra):
            pass
    """
    )
    context = make_context(max_args=5)

    findings = list(TooManyArguments().check(tree, context))

    assert len(findings) == 1
    assert findings[0].code == "TOO_MANY_ARGUMENTS"
    assert findings[0].line == 1
    assert "6 parameters" in findings[0].message


def test_does_not_report_function_at_argument_limit(parse_tree, make_context):
    # A function exactly at the limit must not produce a finding.

    tree = parse_tree(
        """\
        def create_user(name, email, role, active, team):
            pass
    """
    )

    findings = list(TooManyArguments().check(tree, make_context(max_args=5)))

    assert findings == []


def test_counts_keyword_only_varargs_and_kwargs(parse_tree, make_context):
    # Async functions and every supported parameter category must be counted.

    tree = parse_tree(
        """\
        async def flex(a, b, *args, required, **kwargs):
            pass
    """
    )

    findings = list(TooManyArguments().check(tree, make_context(max_args=4)))

    assert len(findings) == 1
    assert "5 parameters" in findings[0].message


def test_excludes_self_and_cls(parse_tree, make_context):
    # Instance and class receiver parameters should not count as user parameters.

    tree = parse_tree(
        """\
        class Example:
            def method(self, a, b, c, d):
                pass

            @classmethod
            def build(cls, a, b, c, d):
                pass
    """
    )

    findings = list(TooManyArguments().check(tree, make_context(max_args=4)))

    assert findings == []
