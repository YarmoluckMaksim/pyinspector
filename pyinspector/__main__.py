import sys
from pyinspector.analyzer import Analyzer
from pyinspector.report import format_report
from pyinspector.imports import build_import_graph, format_import_tree, find_cycles

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m pyinspector <project_dir>")
        sys.exit(1)
    else:
        path = sys.argv[1]
    try:
        findings, stats = Analyzer().analyze(path)
        print(format_report(findings, stats))
        graph = build_import_graph(path)
        print("\nImport graph:")
        print(format_import_tree(graph))
        cycles = find_cycles(graph)
        if cycles:
            print("\nCircular imports:")
            for cycle in cycles:
                print("  " + " -> ".join(cycle))
        else:
            print("\nNo circular imports.")
    except (FileNotFoundError, NotADirectoryError) as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()