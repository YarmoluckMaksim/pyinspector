"""Pravidlo DEEP_NESTING: hlásí bloky kódu vnořené hlouběji, než povoluje konfigurace."""

import ast

from pyinspector.models import Finding, Context
from pyinspector.registry import Rule, register_rule


@register_rule
class DeepNesting(Rule):
    """Kontroluje příliš hluboké vnoření bloků kódu."""

    code: str = "DEEP_NESTING"

    def check(self, tree: ast.AST, context: Context) -> list[Finding]:
        """
        Prochází AST strom a hledá příliš hluboké vnoření kódu.

        Při překročení nastaveného limitu vytvoří nález.

        Args:
            tree: AST strom analyzovaného souboru.
            context: Kontext analýzy obsahující konfiguraci a cestu k souboru.

        Returns:
            Seznam nalezených problémů.
        """
        findings: list[Finding] = []
        # Vnořená třída návštěvníka má vlastní self, proto si pravidlo
        # uložíme pod jiným jménem a kód bereme z něj.
        self_rule = self

        class NestingVisitor(ast.NodeVisitor):
            """Sleduje hloubku vnoření jednotlivých bloků kódu."""

            def __init__(self) -> None:
                """Inicializuje aktuální hloubku vnoření."""
                self.depth: int = 0

            def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
                """
                Zpracuje běžnou funkci a sleduje její vlastní vnoření.

                Args:
                    node: Uzel definice funkce.
                """
                self.visit_function(node)

            def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
                """
                Zpracuje asynchronní funkci a sleduje její vlastní vnoření.

                Args:
                    node: Uzel definice asynchronní funkce.
                """
                self.visit_function(node)

            def visit_function(
                self, node: ast.FunctionDef | ast.AsyncFunctionDef
            ) -> None:
                """
                Zpracuje tělo funkce s vlastní hloubkou vnoření.

                Původní hloubku uloží a po dokončení ji obnoví.

                Args:
                    node: Uzel definice funkce (běžné nebo asynchronní).
                """
                saved_depth: int = self.depth
                self.depth = 0

                # Projdeme obsah funkce.
                self.generic_visit(node)

                # Obnovíme hloubku vnoření před vstupem do funkce.
                self.depth = saved_depth

            def visit_If(self, node: ast.If) -> None:
                """
                Zkontroluje hloubku vnoření podmínky if.

                Args:
                    node: Uzel podmínky if.
                """
                self.check_nesting(node)

            def visit_For(self, node: ast.For) -> None:
                """
                Zkontroluje hloubku vnoření cyklu for.

                Args:
                    node: Uzel cyklu for.
                """
                self.check_nesting(node)

            def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
                """
                Zkontroluje hloubku vnoření asynchronního cyklu for.

                Args:
                    node: Uzel asynchronního cyklu for.
                """
                self.check_nesting(node)

            def visit_While(self, node: ast.While) -> None:
                """
                Zkontroluje hloubku vnoření cyklu while.

                Args:
                    node: Uzel cyklu while.
                """
                self.check_nesting(node)

            def visit_Try(self, node: ast.Try) -> None:
                """
                Zkontroluje hloubku vnoření bloku try.

                Args:
                    node: Uzel bloku try.
                """
                self.check_nesting(node)

            def check_nesting(self, node: ast.AST) -> None:
                """
                Zvýší hloubku vnoření a ověří její překročení limitu.

                Pokud je limit překročen, přidá do výsledků nález.

                Args:
                    node: Uzel bloku (if, for, async for, while, try).
                """
                # Zvýšíme aktuální hloubku vnoření.
                self.depth += 1

                # Porovnáme aktuální hloubku s nastaveným limitem.
                if self.depth > context.config.max_nesting:
                    findings.append(
                        Finding(
                            file=context.file,
                            line=node.lineno,
                            code=self_rule.code,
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
