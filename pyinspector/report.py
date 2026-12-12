"""Formátování nálezů a statistik do textového reportu, volitelně s ANSI barvami."""

from pyinspector.models import Finding, Stats


# ANSI escape sekvence pro barvy v terminálu.
RED = "\033[31m"
YELLOW = "\033[33m"
GREEN = "\033[32m"
GRAY = "\033[90m"
RESET = "\033[0m"

# Kódy pravidel, které se v reportu zvýrazní červeně místo žlutě.
SERIOUS: set[str] = {"SYNTAX_ERROR", "COMPLEX_FUNCTION"}


def paint(text: str, code: str, color: bool) -> str:
    """
    Obalí text ANSI barvou, pokud jsou barvy zapnuté.

    Args:
        text: Text k obarvení.
        code: ANSI sekvence barvy, např. RED.
        color: Zda barvy použít; volající je obvykle zapíná jen
            při výstupu do terminálu (sys.stdout.isatty()).

    Returns:
        Obarvený text, nebo původní text, pokud je color False.
    """
    if color:
        return f"{code}{text}{RESET}"
    return text


def format_report(findings: list[Finding], stats: Stats, color: bool = False) -> str:
    """
    Sestaví textový report z nálezů a statistik.

    Args:
        findings: Seznam nálezů.
        stats: Statistiky projektu.
        color: Zda použít ANSI barvy.

    Returns:
        Víceřádkový report připravený k vypsání.
    """
    lines: list[str] = []
    sorted_findings = sorted(findings, key=lambda f: (f.file, f.line))

    if not sorted_findings:
        lines.append(paint("No issues found.", GREEN, color))
    for finding in sorted_findings:
        location = paint(f"{finding.file}:{finding.line}:", GRAY, color)
        code_color = RED if finding.code in SERIOUS else YELLOW
        rule = paint(finding.code, code_color, color)
        lines.append(f"{location} {rule} - {finding.message}")

    lines.append(f"\nTotal files analyzed: {stats.files}")
    lines.append(f"Total functions: {stats.functions}")
    lines.append(f"Total classes: {stats.classes}")
    lines.append(f"Total imports: {stats.imports}")
    lines.append(f"Total syntax errors: {stats.syntax_errors}")

    total_issues = len(findings)
    issues_color = RED if total_issues else GREEN
    lines.append(paint(f"Total issues found: {total_issues}", issues_color, color))

    return "\n".join(lines)
