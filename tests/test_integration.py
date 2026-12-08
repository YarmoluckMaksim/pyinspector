import subprocess
import sys

import pytest

from pyinspector.analyzer import Analyzer
from pyinspector.report import format_report


def test_analyzer_processes_multiple_files_and_continues_after_syntax_error(integration_project):
    # The analyzer should report syntax errors while still analyzing valid files.

    # Analyze both the valid fixture and the intentionally broken fixture.
    findings, stats = Analyzer().analyze(str(integration_project))

    # Collect rule codes so the test can verify findings from several parts of the run.
    codes = [finding.code for finding in findings]

    assert stats.files == 2
    assert stats.functions == 3
    assert stats.classes == 1
    assert stats.imports == 1
    assert stats.syntax_errors == 1
    assert "SYNTAX_ERROR" in codes
    assert "TOO_MANY_ARGUMENTS" in codes


def test_analyzer_returns_deterministically_sorted_findings(integration_project):
    # Repeated analyses should produce findings in the same file and line order.

    # Run the analyzer twice to verify that output does not depend on iteration order.
    first_findings, _ = Analyzer().analyze(str(integration_project))
    second_findings, _ = Analyzer().analyze(str(integration_project))

    assert first_findings == second_findings
    assert first_findings == sorted(first_findings)


def test_analyzer_rejects_missing_project_path(tmp_path):
    # A nonexistent project path should raise FileNotFoundError.

    # The temporary directory exists, but this particular child path does not.
    missing = tmp_path / "missing_project"

    with pytest.raises(FileNotFoundError, match="Project not found"):
        Analyzer().analyze(str(missing))


def test_analyzer_rejects_file_instead_of_directory(tmp_path):
    # An existing file should not be accepted as a project directory.

    project_file = tmp_path / "project.py"
    project_file.write_text("value = 1\n", encoding="utf-8")

    with pytest.raises(NotADirectoryError, match="Not a directory"):
        Analyzer().analyze(str(project_file))


def test_text_report_contains_summary_and_findings(integration_project):
    # The report formatter should include both findings and aggregate statistics.

    findings, stats = Analyzer().analyze(str(integration_project))

    report = format_report(findings, stats)

    assert "SYNTAX_ERROR" in report
    assert "Total files analyzed: 2" in report
    assert "Total functions: 3" in report
    assert "Total classes: 1" in report
    assert "Total imports: 1" in report


def test_cli_analyzes_fixture_project(integration_project):
    # The module entry point should run and print a complete text report.

    # Run pyinspector as a real subprocess instead of calling its Python function directly.
    project_root = integration_project.parents[2]

    result = subprocess.run(
        [sys.executable, "-m", "pyinspector", str(integration_project)],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "SYNTAX_ERROR" in result.stdout
    assert "Total files analyzed: 2" in result.stdout


def test_cli_rejects_missing_project(tmp_path, integration_project):
    # The CLI should print an error and use a nonzero exit status for missing paths.

    # Project root is only needed as a valid subprocess working directory.
    project_root = integration_project.parents[2]
    missing = tmp_path / "missing_project"

    result = subprocess.run(
        [sys.executable, "-m", "pyinspector", str(missing)],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert "Error:" in result.stdout
    assert "Project not found" in result.stdout
