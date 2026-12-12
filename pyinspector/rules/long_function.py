
import ast

from pyinspector.models import Finding
from pyinspector.registry import Rule, register_rule


@register_rule
class LongFunction(Rule):
    """Kontroluje funkce, které překračují povolenou délku."""

    code = "LONG_FUNCTION"

    def check(self, tree, context):
        """
        Vyhledává příliš dlouhé funkce v AST stromu.

        Délka funkce se určuje podle počtu řádků od jejího
        začátku do konce. Pokud překročí nastavený limit,
        vytvoří se nález.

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
                count = node.end_lineno - node.lineno + 1

                # Porovnáme délku funkce s nastaveným limitem.
                if count > context.config.max_function_length:

                    # Vytvoříme nález pro příliš dlouhou funkci.
                    yield Finding(
                        file=context.file,
                        line=node.lineno,
                        code=self.code,
                        message=f"Function {node.name} has {count} lines."
                    )
