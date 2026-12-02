import ast

from pyinspector.models import Finding
from pyinspector.registry import Rule, register_rule


@register_rule
class TooManyArguments(Rule):
    code = "TOO_MANY_ARGUMENTS"
    def check(self, tree, context):
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                positional = node.args.posonlyargs + node.args.args
                count = len(node.args.kwonlyargs) + len(positional)
                if node.args.vararg is not None:
                    count += 1
                if node.args.kwarg is not None:
                    count += 1
                if positional and positional[0].arg == "self" or positional and positional[0].arg == "cls":
                    count -= 1
                if count > context.config.max_args:
                    yield Finding(
                        file=context.file, 
                        line=node.lineno, 
                        code=self.code, 
                        message=f"Function {node.name} has {count} parameters.")
                