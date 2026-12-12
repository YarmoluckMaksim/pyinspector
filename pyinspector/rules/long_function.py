"""Pravidlo LONG_FUNCTION: hlásí funkce, které mají více řádků, než povoluje konfigurace."""

import ast

from collections.abc import Iterator

from pyinspector.models import Finding, Context
from pyinspector.registry import Rule, register_rule


@register_rule
class LongFunction(Rule):
    """Kontroluje funkce, které překračují povolenou délku."""

    code: str = "LONG_FUNCTION"

    def check(self, tree: ast.AST, context: Context) -> Iterator[Finding]:
        """
        Vyhledává příliš dlouhé funkce v AST stromu.

        Délka funkce se určuje podle počtu řádků od jejího
        začátku do konce.

        Args:
            tree: AST strom analyzovaného souboru.
            context: Kontext analýzy obsahující konfiguraci a cestu k souboru.

        Yields:
            Finding: Nález pro každou funkci překračující povolenou délku.
        """
        # Projdeme všechny uzly AST stromu.
        for node in ast.walk(tree):

            # Vyhledáme běžné a asynchronní funkce.
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):

                # Vypočítáme počet řádků funkce.
                # end_lineno je v typech Optional; u uzlů z ast.parse je
                # vždy vyplněné, fallback jen uspokojí typovou kontrolu.
                end_line: int = node.end_lineno or node.lineno
                count: int = end_line - node.lineno + 1

                # Porovnáme délku funkce s nastaveným limitem.
                if count > context.config.max_function_length:

                    # Vytvoříme nález pro příliš dlouhou funkci.
                    yield Finding(
                        file=context.file,
                        line=node.lineno,
                        code=self.code,
                        message=f"Function {node.name} has {count} lines."
                    )
