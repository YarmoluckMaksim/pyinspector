import ast

from pyinspector.models import Finding
from pyinspector.registry import Rule, register_rule


@register_rule
class DeepNesting(Rule):
    """Kontroluje příliš hluboké vnoření bloků kódu."""

    code = "DEEP_NESTING"

    def check(self, tree, context):
        """
        Prochází AST strom a hledá příliš hluboké vnoření kódu.

        Při překročení nastaveného limitu vytvoří nález.

        Args:
            tree: AST strom analyzovaného souboru.
            context: Kontext analýzy obsahující konfiguraci a cestu k souboru.

        Returns:
            Seznam nalezených problémů.
        """
        findings = []

        class NestingVisitor(ast.NodeVisitor):
            """Sleduje hloubku vnoření jednotlivých bloků kódu."""

            def __init__(self):
                """Inicializuje aktuální hloubku vnoření."""
                self.depth = 0

            def visit_FunctionDef(self, node):
                """Zpracuje běžnou funkci a sleduje její vlastní vnoření."""
                self.visit_function(node)

            def visit_AsyncFunctionDef(self, node):
                """Zpracuje asynchronní funkci a sleduje její vlastní vnoření."""
                self.visit_function(node)

            def visit_function(self, node):
                """
                Zpracuje tělo funkce s vlastní hloubkou vnoření.

                Původní hloubku uloží a po dokončení ji obnoví.
                """
                saved_depth = self.depth
                self.depth = 0

                # Projdeme obsah funkce.
                self.generic_visit(node)

                # Obnovíme hloubku vnoření před vstupem do funkce.
                self.depth = saved_depth

            def visit_If(self, node):
                """Zkontroluje hloubku vnoření podmínky if."""
                self.check_nesting(node)

            def visit_For(self, node):
                """Zkontroluje hloubku vnoření cyklu for."""
                self.check_nesting(node)

            def visit_AsyncFor(self, node):
                """Zkontroluje hloubku vnoření asynchronního cyklu for."""
                self.check_nesting(node)

            def visit_While(self, node):
                """Zkontroluje hloubku vnoření cyklu while."""
                self.check_nesting(node)

            def visit_Try(self, node):
                """Zkontroluje hloubku vnoření bloku try."""
                self.check_nesting(node)

            def check_nesting(self, node):
                """
                Zvýší hloubku vnoření a ověří její překročení limitu.

                Pokud je limit překročen, přidá do výsledků nález.
                """
                # Zvýšíme aktuální hloubku vnoření.
                self.depth += 1

                # Porovnáme aktuální hloubku s nastaveným limitem.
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

                # Pokračujeme v procházení vnořených bloků.
                self.generic_visit(node)

                # Po opuštění bloku snížíme hloubku vnoření.
                self.depth -= 1

        # Vytvoříme návštěvníka a spustíme analýzu AST stromu.
        visitor = NestingVisitor()
        visitor.visit(tree)

        # Vrátíme seznam nalezených problémů.
        return findings

