import ast

from pyinspector.models import Finding
from pyinspector.registry import Rule, register_rule


@register_rule
class LongFunction(Rule):
    code = "LONG_FUNCTION"
    def check(self, tree, context):
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                count = node.end_lineno - node.lineno + 1
                if count > context.config.max_function_length:
                    yield Finding(
                        file=context.file, 
                        line=node.lineno, 
                        code=self.code, 
                        message=f"Function {node.name} has {count} lines.")
                