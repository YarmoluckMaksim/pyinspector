import ast

from pyinspector.models import Finding
from pyinspector.registry import Rule, register_rule


@register_rule
class ComplexFunction(Rule):
    code = "COMPLEX_FUNCTION"

    def check(self, tree, context):
        findings = []

        class ComplexityVisitor(ast.NodeVisitor):

            def __init__(self):
                self.complexity = 1

            def visit_FunctionDef(self, node):
                pass  # vnořené funkce se počítají zvlášť

            def visit_AsyncFunctionDef(self, node):
                pass

            def visit_If(self, node):
                self.complexity += 1
                self.generic_visit(node)

            def visit_For(self, node):
                self.complexity += 1
                self.generic_visit(node)

            def visit_AsyncFor(self, node):
                self.complexity += 1
                self.generic_visit(node)

            def visit_While(self, node):
                self.complexity += 1
                self.generic_visit(node)

            def visit_Try(self, node):
                self.complexity += 1
                self.generic_visit(node)

            def visit_BoolOp(self, node):
                self.complexity += len(node.values) - 1
                self.generic_visit(node)

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                visitor = ComplexityVisitor()
                for stmt in node.body:
                    visitor.visit(stmt)

                if visitor.complexity > context.config.max_complexity:
                    findings.append(
                        Finding(
                            file=context.file,
                            line=node.lineno,
                            code=self.code,
                            message=(
                                f"Function {node.name} has complexity "
                                f"{visitor.complexity}, exceeding limit "
                                f"of {context.config.max_complexity}."
                            )
                        )
                    )

        return findings