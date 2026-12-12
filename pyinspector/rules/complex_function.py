"""Pravidlo COMPLEX_FUNCTION: hlásí funkce s příliš vysokou cyklomatickou složitostí."""

import ast

from pyinspector.models import Finding, Context
from pyinspector.registry import Rule, register_rule


@register_rule
class ComplexFunction(Rule):
    """Kontroluje cyklomatickou složitost funkcí v Python kódu."""

    code: str = "COMPLEX_FUNCTION"

    def check(self, tree: ast.AST, context: Context) -> list[Finding]:
        """
        Analyzuje funkce v AST stromu a hledá příliš složité funkce.

        Složitost se zvyšuje při výskytu podmínek, cyklů,
        výjimek a logických operátorů.

        Args:
            tree: AST strom analyzovaného souboru.
            context: Kontext analýzy obsahující konfiguraci a cestu k souboru.

        Returns:
            Seznam nalezených problémů.
        """
        findings: list[Finding] = []

        class ComplexityVisitor(ast.NodeVisitor):
            """Počítá cyklomatickou složitost jednotlivých funkcí."""

            def __init__(self) -> None:
                """Nastaví výchozí složitost funkce na hodnotu 1."""
                self.complexity: int = 1

            def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
                """
                Přeskočí vnořené funkce, které se analyzují samostatně.

                Args:
                    node: Uzel vnořené funkce.
                """
                pass

            def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
                """
                Přeskočí vnořené asynchronní funkce.

                Args:
                    node: Uzel vnořené asynchronní funkce.
                """
                pass

            def visit_If(self, node: ast.If) -> None:
                """
                Zvýší složitost při výskytu podmínky if.

                Args:
                    node: Uzel podmínky if.
                """
                self.complexity += 1
                self.generic_visit(node)

            def visit_For(self, node: ast.For) -> None:
                """
                Zvýší složitost při výskytu cyklu for.

                Args:
                    node: Uzel cyklu for.
                """
                self.complexity += 1
                self.generic_visit(node)

            def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
                """
                Zvýší složitost při výskytu asynchronního cyklu for.

                Args:
                    node: Uzel asynchronního cyklu for.
                """
                self.complexity += 1
                self.generic_visit(node)

            def visit_While(self, node: ast.While) -> None:
                """
                Zvýší složitost při výskytu cyklu while.

                Args:
                    node: Uzel cyklu while.
                """
                self.complexity += 1
                self.generic_visit(node)

            def visit_Try(self, node: ast.Try) -> None:
                """
                Zvýší složitost při použití bloku try.

                Args:
                    node: Uzel bloku try.
                """
                self.complexity += 1
                self.generic_visit(node)

            def visit_BoolOp(self, node: ast.BoolOp) -> None:
                """
                Zvýší složitost podle počtu logických operátorů.

                Args:
                    node: Uzel logického výrazu (and / or).
                """
                self.complexity += len(node.values) - 1
                self.generic_visit(node)

        # Projdeme všechny uzly AST stromu a vyhledáme funkce.
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):

                # Vytvoříme návštěvníka pro výpočet složitosti funkce.
                visitor = ComplexityVisitor()

                # Projdeme jednotlivé příkazy uvnitř funkce.
                for stmt in node.body:
                    visitor.visit(stmt)

                # Porovnáme složitost funkce s nastaveným limitem.
                if visitor.complexity > context.config.max_complexity:

                    # Pokud je limit překročen, vytvoříme nález.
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
        # Vrátíme seznam nalezených problémů.
        return findings
