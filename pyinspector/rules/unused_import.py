
import ast

from pyinspector.models import Finding
from pyinspector.registry import Rule, register_rule


@register_rule
class UnusedImport(Rule):
    code = "UNUSED_IMPORT"

    def check(self, tree, context):
        findings = []

        imported_names = []

        # Najdeme vsechny importy
        for node in ast.walk(tree):

            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.asname or alias.name.split(".")[0]

                    imported_names.append(
                        (name, alias.name, node.lineno)
                    )

            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name == "*":
                        continue

                    name = alias.asname or alias.name

                    imported_names.append(
                        (name, alias.name, node.lineno)
                    )

        # Najdeme pouzita jmena
        used_names = {
            node.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Name)
            and isinstance(node.ctx, ast.Load)
        }

        # Porovname importy s pouzitymi jmeny
        for name, original_name, line in imported_names:

            if name not in used_names:
                findings.append(
                    Finding(
                        file=context.file,
                        line=line,
                        code=self.code,
                        message=f"Import '{original_name}' is not used."
                    )
                )

        return findings
