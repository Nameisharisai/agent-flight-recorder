import argparse
import json
from pathlib import Path
from .models import Comparison
from .demo import demo_comparison
from .evaluator import compare

def main():
    parser = argparse.ArgumentParser(description="Compare AI agent trace release contracts")
    parser.add_argument("--input", type=Path, help="JSON comparison; omit for synthetic demo")
    args = parser.parse_args()
    try:
        data = Comparison.model_validate_json(args.input.read_text(encoding="utf-8")) if args.input else demo_comparison()
        report = compare(data.baseline, data.candidate, data.policy)
    except (OSError, ValueError) as error:
        parser.exit(2, f"Invalid input: {error}\n")
    print(json.dumps(report, indent=2))
    return 0 if report["gate"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
