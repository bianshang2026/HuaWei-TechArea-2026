"""Inspect saved public execution evidence without contacting a model or simulator."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from career_sim_runner.execution_acceptance import inspect_run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run",
        required=True,
        type=Path,
        help="Participant-owned saved output directory",
    )
    args = parser.parse_args()
    try:
        report = inspect_run(args.run)
    except (OSError, ValueError, RuntimeError) as exc:
        print(
            json.dumps(
                {"status": "audit_unavailable", "error": str(exc), "new_model_calls": 0}
            )
        )
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "minimum_evidence_present" else 1


if __name__ == "__main__":
    raise SystemExit(main())
