import sys
from pyinspector.analyzer import Analyzer
from pyinspector.report import format_report, paint, GREEN, RED
from pyinspector.imports import build_import_graph, format_import_tree, find_cycles
import argparse
from pyinspector.models import Config

def main():
    parser = argparse.ArgumentParser(prog="pyinspector", description="Static analyzer for Python projects.")
    parser.add_argument("project_dir", help="path to the project folder")
    parser.add_argument("--max-args", type=int, default=5)
    parser.add_argument("--max-nesting", type=int, default=3)
    parser.add_argument("--max-complexity", type=int, default=10)
    parser.add_argument("--max-function-length", type=int, default=50)
    args = parser.parse_args()

    path = args.project_dir
    config = Config(
        max_args=args.max_args,
        max_nesting=args.max_nesting,
        max_complexity=args.max_complexity,
        max_function_length=args.max_function_length,
    )
    try:
        findings, stats = Analyzer(config).analyze(path)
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
    except (FileNotFoundError, NotADirectoryError) as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()