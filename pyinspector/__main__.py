"""Vstupní bod příkazové řádky: spustí analýzu projektu a vypíše report a graf importů."""

import argparse
import sys
from pathlib import Path

from pyinspector.analyzer import Analyzer
from pyinspector.html_report import format_html_report
from pyinspector.imports import build_import_graph, find_cycles, format_import_tree
from pyinspector.models import Config
from pyinspector.report import GREEN, RED, format_report, paint


def positive_int(value: str) -> int:
    """
    Převede argument příkazové řádky na kladné celé číslo.

    Args:
        value: Text zadaný uživatelem.

    Returns:
        Hodnota jako int (alespoň 1).

    Raises:
        argparse.ArgumentTypeError: Pokud hodnota není celé číslo nebo je menší než 1.
    """
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid integer: {value!r}") from None
    if number < 1:
        raise argparse.ArgumentTypeError(f"must be at least 1, got {number}")
    return number


def main() -> None:
    """
    Zpracuje argumenty příkazové řádky, analyzuje projekt a vypíše výsledky.

    Raises:
        SystemExit: Při chybných argumentech (vyvolá argparse) nebo
            s kódem 1, pokud zadaná cesta neexistuje, není adresář,
            nebo se nepodaří zapsat HTML report (--html).
    """
    defaults = Config()
    parser = argparse.ArgumentParser(prog="pyinspector", description="Static analyzer for Python projects.")
    parser.add_argument("project_dir", help="path to the project folder")
    parser.add_argument(
        "--max-args", type=positive_int, default=defaults.max_args, metavar="N",
        help=f"maximum number of function parameters (default: {defaults.max_args})",
    )
    parser.add_argument(
        "--max-nesting", type=positive_int, default=defaults.max_nesting, metavar="N",
        help=f"maximum block nesting depth (default: {defaults.max_nesting})",
    )
    parser.add_argument(
        "--max-complexity", type=positive_int, default=defaults.max_complexity, metavar="N",
        help=f"maximum cyclomatic complexity of a function (default: {defaults.max_complexity})",
    )
    parser.add_argument(
        "--max-function-length", type=positive_int, default=defaults.max_function_length, metavar="N",
        help=f"maximum function length in lines (default: {defaults.max_function_length})",
    )
    parser.add_argument("--html", metavar="PATH", help="also save a standalone HTML report to PATH")
    args = parser.parse_args()

    path: str = args.project_dir
    config = Config(
        max_args=args.max_args,
        max_nesting=args.max_nesting,
        max_complexity=args.max_complexity,
        max_function_length=args.max_function_length,
    )
    try:
        findings, stats = Analyzer(config).analyze(path)
    # Chybnou cestu zadal uživatel, nejde o chybu programu: místo tracebacku
    # vypíšeme srozumitelnou hlášku a skončíme s nenulovým kódem.
    except (FileNotFoundError, NotADirectoryError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Barvy zapínáme jen při výstupu do terminálu; při přesměrování do
    # souboru nebo roury by ANSI sekvence zůstaly v textu jako smetí.
    color = sys.stdout.isatty()
    print(format_report(findings, stats, color=color))
    graph = build_import_graph(path)
    print("\nImport graph:")
    print(format_import_tree(graph))
    cycles = find_cycles(graph)
    if cycles:
        print(paint("\nCircular imports:", RED, color))
        for cycle in cycles:
            print(paint("  " + " -> ".join(cycle), RED, color))
    else:
        print(paint("\nNo circular imports.", GREEN, color))

    # HTML report je doplněk: textový výstup výše zůstává beze změny.
    if args.html:
        html = format_html_report(findings, stats, graph, cycles, path)
        try:
            Path(args.html).write_text(html, encoding="utf-8")
        except OSError as e:
            print(f"Error: cannot write HTML report to {args.html}: {e.strerror or e}", file=sys.stderr)
            sys.exit(1)
        print(f"HTML report saved to {args.html}")


if __name__ == "__main__":
    main()
