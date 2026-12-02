import ast

from pyinspector.models import Finding
from pyinspector.registry import Rule, register_rule


@register_rule
class TooManyArguments(Rule):
    code = "TOO_MANY_ARGUMENTS"
    def check(self, tree, context):
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                count = len(node.args.args)
                if count > context.config.max_args:
                    yield Finding(
                        file=context.file, 
                        line=node.lineno, 
                        code=self.code, 
                        message=f"Function {node.name} has {count} parameters.")
                