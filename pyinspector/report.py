from pyinspector.models import Finding, Stats


def format_report(findings: list[Finding], stats: Stats) -> str:
    lines = []
    sorted_findings = sorted(findings, key=lambda f: (f.file, f.line))

    if not sorted_findings:
        lines.append("No issues found.")
    for finding in sorted_findings:
        lines.append(f"{finding.file}:{finding.line}: {finding.code} - {finding.message}")
    lines.append(f"\nTotal files analyzed: {stats.files}")
    lines.append(f"Total functions: {stats.functions}")
    lines.append(f"Total classes: {stats.classes}")
    lines.append(f"Total imports: {stats.imports}")
    lines.append(f"Total syntax errors: {stats.syntax_errors}")

    total_issues = len(findings)
    lines.append(f"Total issues found: {total_issues}")
    
    return "\n".join(lines)


