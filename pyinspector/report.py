from pyinspector.models import Finding, Stats


RED = "\033[31m"
YELLOW = "\033[33m"
GREEN = "\033[32m"
GRAY = "\033[90m"
RESET = "\033[0m"

SERIOUS = {"SYNTAX_ERROR", "COMPLEX_FUNCTION"}


def paint(text: str, code: str, color: bool) -> str:
    if color:
        return f"{code}{text}{RESET}"
    return text


def format_report(findings: list[Finding], stats: Stats, color: bool = False) -> str:
    lines = []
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