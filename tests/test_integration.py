import subprocess
import sys
from pathlib import Path

import pytest

from pyinspector import registry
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
    assert "Error:" in result.stderr
    assert "Project not found" in result.stderr


def run_cli(args, cwd):
    # Run the CLI as a subprocess and return the completed process.
    return subprocess.run(
        [sys.executable, "-m", "pyinspector", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def test_project_inside_venv_directory_is_analyzed(tmp_path):
    # Excluded names are matched only inside the project, not in its own path.
    project = tmp_path / "venv" / "myproj"
    project.mkdir(parents=True)
    (project / "main.py").write_text("import os\n", encoding="utf-8")
    (project / ".venv").mkdir()
    (project / ".venv" / "lib.py").write_text("import sys\n", encoding="utf-8")

    findings, stats = Analyzer().analyze(str(project))

    assert stats.files == 1
    assert [f.file for f in findings] == ["main.py"]


def test_deeply_nested_expression_becomes_syntax_error(tmp_path):
    # A RecursionError from ast.parse must not stop the analysis of other files.
    (tmp_path / "huge.py").write_text("x = " + "+".join(["1"] * 200_000) + "\n", encoding="utf-8")
    (tmp_path / "ok.py").write_text("import os\n", encoding="utf-8")

    findings, stats = Analyzer().analyze(str(tmp_path))

    assert stats.files == 2
    assert stats.syntax_errors == 1
    assert ("huge.py", "SYNTAX_ERROR") in [(f.file, f.code) for f in findings]
    assert ("ok.py", "UNUSED_IMPORT") in [(f.file, f.code) for f in findings]


def test_null_byte_becomes_syntax_error(tmp_path, monkeypatch):
    # Windows and antivirus tooling may remove a real temp file containing a null byte.
    # Mock discovery and bytes instead, while keeping ast.parse() real.
    nul_file = tmp_path / "nul.py"

    original_read_bytes = Path.read_bytes

    monkeypatch.setattr(
        Path,
        "rglob",
        lambda self, pattern="*.py": [nul_file] if self == tmp_path and pattern == "*.py" else [],
    )
    monkeypatch.setattr(
        Path,
        "read_bytes",
        lambda self: b"x = 1\x00\n" if self == nul_file else original_read_bytes(self),
    )

    findings, stats = Analyzer().analyze(str(tmp_path))

    assert stats.files == 1
    assert stats.syntax_errors == 1
    assert findings[0].code == "SYNTAX_ERROR"


def test_failing_rule_does_not_stop_analysis(tmp_path, monkeypatch):
    # An exception inside one rule is reported and the other rules still run.
    class BrokenRule(registry.Rule):
        code = "BROKEN"

        def check(self, tree, context):
            raise RuntimeError("boom")

    monkeypatch.setattr(registry, "RULES", [BrokenRule, *registry.RULES])
    monkeypatch.setattr("pyinspector.analyzer.RULES", registry.RULES)
    (tmp_path / "main.py").write_text("import os\n", encoding="utf-8")

    findings, _ = Analyzer().analyze(str(tmp_path))

    codes = [f.code for f in findings]
    assert "RULE_ERROR" in codes
    assert "UNUSED_IMPORT" in codes
    assert "BROKEN" in next(f.message for f in findings if f.code == "RULE_ERROR")


def test_bom_and_pep263_encoding_are_parsed(tmp_path):
    # Files with a UTF-8 BOM or a coding declaration are valid Python.
    (tmp_path / "bom.py").write_bytes(b"\xef\xbb\xbfimport os\n")
    (tmp_path / "latin.py").write_bytes(b"# -*- coding: latin-1 -*-\ns = '\xe9'\n")

    findings, stats = Analyzer().analyze(str(tmp_path))

    assert stats.syntax_errors == 0
    assert [(f.file, f.code) for f in findings] == [("bom.py", "UNUSED_IMPORT")]


def test_invalid_encoding_is_still_reported(tmp_path):
    # Bytes that are not valid UTF-8 without a declaration remain an error.
    (tmp_path / "bad.py").write_bytes(b"s = '\xe9'\n")

    findings, stats = Analyzer().analyze(str(tmp_path))

    assert stats.syntax_errors == 1
    assert findings[0].code == "SYNTAX_ERROR"


@pytest.mark.parametrize("option", ["--max-args", "--max-nesting", "--max-complexity", "--max-function-length"])
@pytest.mark.parametrize("value", ["0", "-1", "abc"])
def test_cli_rejects_invalid_limits(option, value, integration_project):
    # Limits must be integers of at least 1; argparse exits with code 2.
    result = run_cli([str(integration_project), option, value], integration_project.parents[2])

    assert result.returncode == 2
    assert option in result.stderr


def test_cli_passes_limits_to_config(integration_project):
    # A raised --max-args limit removes the TOO_MANY_ARGUMENTS finding from the fixture.
    result = run_cli([str(integration_project), "--max-args", "6"], integration_project.parents[2])

    assert result.returncode == 0
    assert "TOO_MANY_ARGUMENTS" not in result.stdout


def test_cli_help_lists_defaults(integration_project):
    # Every limit option has help text showing its default from Config.
    result = run_cli(["--help"], integration_project.parents[2])

    # argparse wraps long help lines, so compare with normalized whitespace.
    help_text = " ".join(result.stdout.split())

    assert result.returncode == 0
    for text in ("(default: 5)", "(default: 3)", "(default: 10)", "(default: 50)"):
        assert text in help_text


def test_cli_empty_project_prints_no_modules(tmp_path, integration_project):
    # An empty folder is analyzed successfully and the import graph says so.
    result = run_cli([str(tmp_path)], integration_project.parents[2])

    assert result.returncode == 0
    assert "Total files analyzed: 0" in result.stdout
    assert "Import graph:\n(no modules)" in result.stdout
