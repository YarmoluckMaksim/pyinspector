import subprocess
import sys
from pathlib import Path

from pyinspector.html_report import format_html_report
from pyinspector.models import Finding, Stats


def test_html_contains_rule_code_and_message():
    # Each finding should appear in the table with its rule code and message.
    findings = [Finding("a.py", 3, "TOO_MANY_ARGUMENTS", "Function 'f' has 7 arguments")]

    html = format_html_report(findings, Stats(files=1), {}, [], "proj")

    assert "TOO_MANY_ARGUMENTS" in html
    assert "Function &#x27;f&#x27; has 7 arguments" in html


def test_html_escapes_special_characters():
    # Text coming from analyzed code must never be injected as raw HTML.
    findings = [Finding("<b>.py", 1, "UNUSED_IMPORT", "<script>alert(1)</script>")]

    html = format_html_report(findings, Stats(), {"<mod>": set()}, [], "<proj>")

    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "&lt;b&gt;.py" in html
    assert "&lt;mod&gt;" in html
    assert "&lt;proj&gt;" in html


def test_html_marks_cycle_nodes():
    # Modules in a circular import are drawn with the "cycle" class and listed below the graph.
    graph = {"main": {"a"}, "a": {"b"}, "b": {"a"}, "leaf": set()}
    cycles = [["a", "b", "a"]]

    html = format_html_report([], Stats(), graph, cycles, "proj")

    assert '<g class="node cycle" data-module="a">' in html
    assert '<g class="node cycle" data-module="b">' in html
    assert '<g class="node" data-module="main">' in html
    assert "a → b → a" in html


def test_html_without_findings_shows_empty_state():
    html = format_html_report([], Stats(), {}, [], "proj")

    assert "No issues found" in html
    assert "No circular imports" in html


def test_cli_writes_html_report(tmp_path, integration_project):
    # The --html option writes the report file and keeps the text output.
    project_root = integration_project.parents[2]
    out = tmp_path / "report.html"

    result = subprocess.run(
        [sys.executable, "-m", "pyinspector", str(integration_project), "--html", str(out)],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "Total files analyzed: 2" in result.stdout
    assert f"HTML report saved to {out}" in result.stdout
    content = out.read_text(encoding="utf-8")
    assert content.startswith("<!DOCTYPE html>")
    assert "SYNTAX_ERROR" in content


def test_html_with_empty_graph():
    # A project without modules shows a placeholder instead of an SVG.
    html = format_html_report([], Stats(), {}, [], "proj")

    assert "No modules found." in html
    assert "<svg" not in html


def test_html_graph_without_imports():
    # Modules without any import edges are still drawn as nodes, without arrows.
    html = format_html_report([], Stats(files=2), {"a": set(), "b": set()}, [], "proj")

    assert '<g class="node" data-module="a">' in html
    assert '<g class="node" data-module="b">' in html
    assert 'marker-end="url(#arrow)"' not in html


def test_html_shows_syntax_error_card():
    html = format_html_report([], Stats(syntax_errors=2), {}, [], "proj")

    assert '<div class="card bad"><div class="label">Syntax errors</div><div class="value">2</div></div>' in html


def test_cli_reports_unwritable_html_path(tmp_path, integration_project):
    # A failed --html write prints a readable error to stderr and exits with code 1.
    result = subprocess.run(
        [sys.executable, "-m", "pyinspector", str(integration_project), "--html", str(tmp_path)],
        cwd=integration_project.parents[2],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert "Error: cannot write HTML report" in result.stderr
    assert "Traceback" not in result.stderr


def test_cycle_finding_is_included_in_html_issues_and_graph():
    # CIRCULAR_IMPORT must be present in both the issue table and graph report.
    findings = [Finding("a.py", 1, "CIRCULAR_IMPORT", "Circular import: a -> b -> a")]
    graph = {"a": {"b"}, "b": {"a"}}
    cycles = [["a", "b", "a"]]

    html = format_html_report(findings, Stats(files=2, imports=2), graph, cycles, "cycle-project")

    assert 'data-code="CIRCULAR_IMPORT"' in html
    assert "Circular import: a -&gt; b -&gt; a" in html
    assert '<g class="node cycle" data-module="a">' in html
    assert '<g class="node cycle" data-module="b">' in html
    assert '<div class="label">Issues</div><div class="value">1</div>' in html


def test_cli_writes_html_for_real_cycle_project(tmp_path):
    # This integration test verifies the complete CLI -> Analyzer -> HTML flow.
    project = tmp_path / "cycle_project"
    project.mkdir()
    (project / "a.py").write_text("import b\n", encoding="utf-8")
    (project / "b.py").write_text("import a\n", encoding="utf-8")
    output = tmp_path / "cycle.html"

    project_root = Path(__file__).resolve().parents[1]

    result = subprocess.run(
        [sys.executable, "-m", "pyinspector", str(project), "--html", str(output)],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "CIRCULAR_IMPORT" in result.stdout

    content = output.read_text(encoding="utf-8")
    assert "CIRCULAR_IMPORT" in content
    assert "a -&gt; b -&gt; a" in content
    assert '<g class="node cycle" data-module="a">' in content
    assert '<g class="node cycle" data-module="b">' in content


def test_cli_writes_html_for_empty_project(tmp_path):
    # Empty projects should generate valid HTML without findings or graph modules.
    project = tmp_path / "empty_project"
    project.mkdir()
    output = tmp_path / "empty.html"

    project_root = Path(__file__).resolve().parents[1]

    result = subprocess.run(
        [sys.executable, "-m", "pyinspector", str(project), "--html", str(output)],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    content = output.read_text(encoding="utf-8")
    assert "No issues found" in content
    assert "No modules found." in content
    assert '<div class="label">Issues</div><div class="value">0</div>' in content
