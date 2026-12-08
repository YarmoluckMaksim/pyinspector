
import ast

from pyinspector.models import Finding
from pyinspector.registry import Rule, register_rule


@register_rule
class DeepNesting(Rule):
    code = "DEEP_NESTING"

    def check(self, tree, context):
        findings = []

        class NestingVisitor(ast.NodeVisitor):

            def __init__(self):
                self.depth = 0

            def visit_FunctionDef(self, node):
                self.visit_function(node)

            def visit_AsyncFunctionDef(self, node):
                self.visit_function(node)

            def visit_function(self, node):
                saved_depth = self.depth
                self.depth = 0
                self.generic_visit(node)
                self.depth = saved_depth

            def visit_If(self, node):
                self.check_nesting(node)

            def visit_For(self, node):
                self.check_nesting(node)

            def visit_AsyncFor(self, node):
                self.check_nesting(node)

            def visit_While(self, node):
                self.check_nesting(node)

            def visit_Try(self, node):
                self.check_nesting(node)

            def check_nesting(self, node):
                self.depth += 1

                if self.depth > context.config.max_nesting:
                    findings.append(
                        Finding(
                            file=context.file,
                            line=node.lineno,
                            code="DEEP_NESTING",
                            message=(
                                f"Code nesting exceeds limit "
                                f"of {context.config.max_nesting}."
                            )
                        )
                    )

                self.generic_visit(node)
                self.depth -= 1

        visitor = NestingVisitor()
        visitor.visit(tree)

        return findings
