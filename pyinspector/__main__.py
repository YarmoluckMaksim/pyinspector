"""Vstupní bod příkazové řádky: spustí analýzu projektu a vypíše report a graf importů."""

import sys
from pyinspector.analyzer import Analyzer
from pyinspector.report import format_report, paint, GREEN, RED
from pyinspector.imports import build_import_graph, format_import_tree, find_cycles
import argparse
from pyinspector.models import Config


def main() -> None:
    """
    Zpracuje argumenty příkazové řádky, analyzuje projekt a vypíše výsledky.

    Raises:
        SystemExit: Při chybných argumentech (vyvolá argparse) nebo
            s kódem 1, pokud zadaná cesta neexistuje nebo není adresář.
    """
    parser = argparse.ArgumentParser(prog="pyinspector", description="Static analyzer for Python projects.")
    parser.add_argument("project_dir", help="path to the project folder")
    parser.add_argument("--max-args", type=int, default=5)
    parser.add_argument("--max-nesting", type=int, default=3)
    parser.add_argument("--max-complexity", type=int, default=10)
    parser.add_argument("--max-function-length", type=int, default=50)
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
    # Chybnou cestu zadal uživatel, nejde o chybu programu: místo tracebacku
    # vypíšeme srozumitelnou hlášku a skončíme s nenulovým kódem.
    except (FileNotFoundError, NotADirectoryError) as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
