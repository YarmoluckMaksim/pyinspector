"""Pravidlo TOO_MANY_ARGUMENTS: hlásí funkce s příliš velkým počtem parametrů."""

import ast

from collections.abc import Iterator

from pyinspector.models import Finding, Context
from pyinspector.registry import Rule, register_rule


@register_rule
class TooManyArguments(Rule):
    """Kontroluje funkce s příliš velkým počtem parametrů."""

    code: str = "TOO_MANY_ARGUMENTS"

    def check(self, tree: ast.AST, context: Context) -> Iterator[Finding]:
        """
        Vyhledává funkce, které překračují povolený počet parametrů.

        Počítá poziční, pojmenované i variabilní parametry.
        U metod odečítá parametr self nebo cls.

        Args:
            tree: AST strom analyzovaného souboru.
            context: Kontext analýzy obsahující konfiguraci a cestu k souboru.

        Yields:
            Finding: Nález pro každou funkci s příliš mnoha parametry.
        """
        # Projdeme všechny uzly AST stromu.
        for node in ast.walk(tree):

            # Vyhledáme běžné a asynchronní funkce.
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):

                # Získáme poziční parametry.
                positional: list[ast.arg] = (
                    node.args.posonlyargs + node.args.args
                )

                # Spočítáme poziční a pouze pojmenované parametry.
                count: int = len(node.args.kwonlyargs) + len(positional)

                # Přičteme variabilní poziční parametr (*args).
                if node.args.vararg is not None:
                    count += 1

                # Přičteme variabilní pojmenovaný parametr (**kwargs).
                if node.args.kwarg is not None:
                    count += 1

                # U metod odečteme automatický parametr self nebo cls.
                if positional and positional[0].arg in ("self", "cls"):
                    count -= 1

                # Porovnáme počet parametrů s nastaveným limitem.
                if count > context.config.max_args:

                    # Vytvoříme nález pro funkci s příliš mnoha parametry.
                    yield Finding(
                        file=context.file,
                        line=node.lineno,
                        code=self.code,
                        message=f"Function {node.name} has {count} parameters."
                    )
