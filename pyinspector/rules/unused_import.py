
import ast

from pyinspector.models import Finding
from pyinspector.registry import Rule, register_rule


@register_rule
class UnusedImport(Rule):
    """Kontroluje importy, které nejsou v Python kódu použity."""

    code = "UNUSED_IMPORT"

    def check(self, tree, context):
        """
        Vyhledává nepoužité importy v AST stromu.

        Nejprve zaznamená všechny importy, následně zjistí
        použitá jména a porovná je s importovanými názvy.

        Args:
            tree: AST strom analyzovaného souboru.
            context: Kontext analýzy obsahující cestu k souboru.

        Returns:
            Seznam nalezených nepoužitých importů.
        """
        findings = []

        # Seznam importovaných názvů, jejich původních názvů a řádků.
        imported_names = []

        # Projdeme AST strom a vyhledáme všechny importy.
        for node in ast.walk(tree):

            # Zpracujeme běžné importy (import modul).
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.asname or alias.name.split(".")[0]

                    imported_names.append(
                        (name, alias.name, node.lineno)
                    )

            # Zpracujeme importy z konkrétního modulu (from ... import ...).
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:

                    # Hromadný import (*) přeskočíme.
                    if alias.name == "*":
                        continue

                    name = alias.asname or alias.name

                    imported_names.append(
                        (name, alias.name, node.lineno)
                    )

        # Zjistíme názvy proměnných a objektů, které se v kódu používají.
        used_names = {
            node.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Name)
            and isinstance(node.ctx, ast.Load)
        }

        # Porovnáme importované názvy s názvy použitými v kódu.
        for name, original_name, line in imported_names:

            # Pokud importovaný název není použit, vytvoříme nález.
            if name not in used_names:
                findings.append(
                    Finding(
                        file=context.file,
                        line=line,
                        code=self.code,
                        message=f"Import '{original_name}' is not used."
                    )
                )

        # Vrátíme seznam nalezených nepoužitých importů.
        return findings
