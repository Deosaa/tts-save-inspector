"""Command-line entry point."""
import argparse
import json
import sys
from inspector import inspect_save, format_report

def main():
    if len(sys.argv) == 1:
        from gui import launch
        return launch()
    parser = argparse.ArgumentParser(description='Inspect a TTS save without modifying it.')
    parser.add_argument('save', help='Path to TTS JSON save')
    parser.add_argument("--json", action="store_true", help="Full machine-readable report")
    args = parser.parse_args()
    try:
        report = inspect_save(args.save)
        print(json.dumps(report, indent=2, ensure_ascii=True) if args.json else format_report(report))
    except (OSError, ValueError, RecursionError) as exc:
        print(f'Inspection failed: {exc}', file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
