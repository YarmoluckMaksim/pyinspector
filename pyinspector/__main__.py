import sys
from pyinspector.analyzer import Analyzer
from pyinspector.report import format_report

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m pyinspector <project_dir>")
        sys.exit(1)
    else:
        path = sys.argv[1]
    try:
        findings, stats = Analyzer().analyze(path)
        print(format_report(findings, stats))
    except (FileNotFoundError, NotADirectoryError) as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()