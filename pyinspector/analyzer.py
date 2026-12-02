
import ast
from pathlib import Path

from pyinspector.models import Config, Context, Stats, Finding
from pyinspector.registry import RULES
import pyinspector.rules

EXCLUDED_DIRS = { "venv", ".venv", ".git", "__pycache__"}


class Analyzer:

    def __init__(self, config: Config | None = None):
        self.config = config or Config()
        self.syntax_errors = []

    def analyze(self, project_path: str):

        path = Path(project_path)

        if not path.exists():
            raise FileNotFoundError(f"Project not found: {path}")

        if not path.is_dir():
            raise NotADirectoryError(f"Not a directory: {path}")

        findings = []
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

            except (SyntaxError, UnicodeDecodeError, OSError) as error:
                stats.syntax_errors += 1
                self.syntax_errors.append((str(file), error))
                findings.append(Finding(
                    file=str(file.relative_to(path)),
                    line=getattr(error, 'lineno', 0) or 0,
                    code="SYNTAX_ERROR",
                    message=f"Cannot parse file: {error}"
                ))
                continue

            # Pocitani statistik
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

            # Spusteni vsech registrovanych pravidel
            for rule_class in RULES:
                rule = rule_class()
                findings.extend(rule.check(tree, context))

        findings.sort()

        return findings, stats
