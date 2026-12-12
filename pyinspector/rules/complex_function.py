
import ast

from pyinspector.models import Finding
from pyinspector.registry import Rule, register_rule


@register_rule
class ComplexFunction(Rule):
    """Kontroluje cyklomatickou složitost funkcí v Python kódu."""

    code = "COMPLEX_FUNCTION"

    def check(self, tree, context):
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
        findings = []

        class ComplexityVisitor(ast.NodeVisitor):
            """Počítá cyklomatickou složitost jednotlivých funkcí."""

            def __init__(self):
                """Nastaví výchozí složitost funkce na hodnotu 1."""
                self.complexity = 1

            def visit_FunctionDef(self, node):
                """Přeskočí vnořené funkce, které se analyzují samostatně."""
                pass

            def visit_AsyncFunctionDef(self, node):
                """Přeskočí vnořené asynchronní funkce."""
                pass

            def visit_If(self, node):
                """Zvýší složitost při výskytu podmínky if."""
                self.complexity += 1
                self.generic_visit(node)

            def visit_For(self, node):
                """Zvýší složitost při výskytu cyklu for."""
                self.complexity += 1
                self.generic_visit(node)

            def visit_AsyncFor(self, node):
                """Zvýší složitost při výskytu asynchronního cyklu for."""
                self.complexity += 1
                self.generic_visit(node)

            def visit_While(self, node):
                """Zvýší složitost při výskytu cyklu while."""
                self.complexity += 1
                self.generic_visit(node)

            def visit_Try(self, node):
                """Zvýší složitost při použití bloku try."""
                self.complexity += 1
                self.generic_visit(node)

            def visit_BoolOp(self, node):
                """Zvýší složitost podle počtu logických operátorů."""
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
