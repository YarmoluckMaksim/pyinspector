"""Hlavní analyzátor, který prochází Python soubory projektu a spouští na nich pravidla."""

import ast
from pathlib import Path

from pyinspector.models import Config, Context, Stats, Finding
from pyinspector.registry import RULES
# Import balíčku pravidel je nutný kvůli vedlejšímu efektu: pravidla se při
# importu zaregistrují do RULES pomocí dekorátoru register_rule.
import pyinspector.rules

# Adresáře, které se při analýze přeskakují. Virtuální prostředí obsahují
# cizí knihovny (tisíce souborů, které nejsou součástí projektu), .git
# a __pycache__ neobsahují zdrojový kód, který by měl smysl kontrolovat.
EXCLUDED_DIRS: set[str] = {"venv", ".venv", ".git", "__pycache__"}


class Analyzer:
    """Prochází projekt, počítá statistiky a sbírá nálezy ze všech pravidel."""

    def __init__(self, config: Config | None = None) -> None:
        """
        Vytvoří analyzátor s danou konfigurací.

        Args:
            config: Konfigurace limitů pro pravidla. Pokud není zadána,
                použije se výchozí Config().
        """
        self.config: Config = config or Config()
        self.syntax_errors: list[tuple[str, Exception]] = []

    def analyze(self, project_path: str) -> tuple[list[Finding], Stats]:
        """
        Analyzuje všechny Python soubory v zadaném adresáři projektu.

        Soubory, které nelze načíst nebo naparsovat, se nepřeskočí potichu,
        ale zapíšou se jako nález SYNTAX_ERROR.

        Args:
            project_path: Cesta ke kořenovému adresáři projektu.

        Returns:
            Dvojice (seřazený seznam nálezů, statistiky projektu).

        Raises:
            FileNotFoundError: Pokud zadaná cesta neexistuje.
            NotADirectoryError: Pokud zadaná cesta není adresář.
        """
        path = Path(project_path)

        if not path.exists():
            raise FileNotFoundError(f"Project not found: {path}")

        if not path.is_dir():
            raise NotADirectoryError(f"Not a directory: {path}")

        findings: list[Finding] = []
        stats = Stats()
        self.syntax_errors = []

        files = sorted(path.rglob("*.py"))

        for file in files:

            if any(excluded in file.parts for excluded in EXCLUDED_DIRS):
                continue

            stats.files += 1

            try:
                source = file.read_text(encoding="utf-8")
                tree = ast.parse(source, filename=str(file))

            # Jeden poškozený soubor (chybná syntaxe, jiné kódování, chybějící
            # práva) nesmí shodit analýzu celého projektu, proto chybu
            # zachytíme a zapíšeme ji jako nález.
            except (SyntaxError, UnicodeDecodeError, OSError) as error:
                stats.syntax_errors += 1
                self.syntax_errors.append((str(file), error))
                findings.append(Finding(
                    file=str(file.relative_to(path)),
                    # OSError ani UnicodeDecodeError nemají lineno.
                    line=getattr(error, 'lineno', 0) or 0,
                    code="SYNTAX_ERROR",
                    message=f"Cannot parse file: {error}"
                ))
                continue

            # Počítání statistik
            for node in ast.walk(tree):

                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    stats.functions += 1

                elif isinstance(node, ast.ClassDef):
                    stats.classes += 1

                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    stats.imports += 1

            # Kontext pro pravidla
            context = Context(
                file=str(file.relative_to(path)),
                config=self.config
            )

            # Spuštění všech registrovaných pravidel
            for rule_class in RULES:
                rule = rule_class()
                findings.extend(rule.check(tree, context))

        findings.sort()

        return findings, stats
