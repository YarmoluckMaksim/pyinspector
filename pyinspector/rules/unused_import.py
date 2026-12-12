"""Pravidlo UNUSED_IMPORT: hlásí importované názvy, které se v souboru nikde nepoužijí."""

import ast

from pyinspector.models import Finding, Context
from pyinspector.registry import Rule, register_rule


@register_rule
class UnusedImport(Rule):
    """Kontroluje importy, které nejsou v Python kódu použity."""

    code: str = "UNUSED_IMPORT"

    def check(self, tree: ast.AST, context: Context) -> list[Finding]:
        """
        Vyhledá nepoužité importy a vrátí jejich seznam.

        Args:
            tree: AST strom analyzovaného souboru.
            context: Kontext analýzy obsahující konfiguraci a cestu k souboru.

        Returns:
            Seznam nálezů, jeden pro každé nepoužité importované jméno.
        """

        findings: list[Finding] = []

        # Uložíme si všechny importované názvy.
        imported_names: list[tuple[str, str, int]] = []

        for node in ast.walk(tree):

            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.asname or alias.name.split(".")[0]
                    imported_names.append((name, alias.name, node.lineno))

            elif isinstance(node, ast.ImportFrom):
                # "from __future__ import ..." mění chování překladače,
                # jména se nikdy nepoužívají přímo, takže je nehlásíme.
                if node.module == "__future__":
                    continue
                for alias in node.names:
                    # Hvězdičkové importy nelze jednoduše kontrolovat.
                    if alias.name == "*":
                        continue

                    name = alias.asname or alias.name
                    imported_names.append((name, alias.name, node.lineno))

        # Zjistíme názvy, které jsou skutečně použité v kódu.
        used_names: set[str] = {
            node.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
        }

        # Porovnáme importované názvy s použitými.
        for name, original_name, line in imported_names:
            if name not in used_names:
                findings.append(
                    Finding(
                        file=context.file,
                        line=line,
                        code=self.code,
                        message=f"Import '{original_name}' is not used.",
                    )
                )

        return findings