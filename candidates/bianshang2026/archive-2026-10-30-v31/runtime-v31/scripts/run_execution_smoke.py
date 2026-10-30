"""Explicitly authorised, bounded live execution acceptance for an installed candidate."""

import argparse
import asyncio
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


async def run_trial(candidate):
    from career_sim_runner.execution_acceptance import inspect_run
    from career_sim_runner.headless_play import play_headless
    from career_sim_runner.install import load_active_install
    from career_sim_runner.installed_policy import verify_installed_submission

    candidate = Path(candidate).resolve()
    record = load_active_install()
    if record is None or Path(record.submission_dir).resolve() != candidate:
        raise ValueError(
            "Candidate must first be loaded in place with sessions preserved; no automatic reset/install is performed"
        )
    if not str(record.manifest.get("name", "")).startswith(
        "CareerSurvivor v29 candidate:"
    ):
        raise ValueError("This trial requires the reviewed v29 execution candidate")
    verify_installed_submission(record)
    updates = {
        "PATH": str(Path(sys.executable).resolve().parent) + os.pathsep + os.environ.get("PATH", ""),
        "CAREER_EXECUTION_SMOKE": "1",
        "CAREER_EXECUTION_GUARD": "0",
        "CAREER_RUN_LIMITS": json.dumps(
            {
                "max_actions": 45,
                "max_tool_calls": 140,
                "max_reported_tokens": 1000000,
                "max_stalled_turns": 1,
                "idle_timeout_s": 90,
                "no_progress_timeout_s": 180,
            }
        ),
    }
    old = {key: os.environ.get(key) for key in updates}
    try:
        os.environ.update(updates)
        # No submission argument: never invoke the official installer's workspace reset.
        report, _report_path = await play_headless(submission_dir=None, timeout_s=900)
    finally:
        for key, value in old.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    output = Path(report.output_dir)
    checkpoint = json.loads((output / "checkpoint.json").read_text(encoding="utf-8"))
    acceptance = inspect_run(output)
    reached = (
        report.termination_reason == "execution_smoke:scope_reached"
        and checkpoint.get("stop_status") == "acknowledged"
        and acceptance["status"] == "minimum_evidence_present"
        and not report.ending_score
    )
    result = {
        "status": "minimum_execution_evidence_observed"
        if reached
        else "execution_not_accepted",
        "output_dir": str(output),
        "termination_reason": report.termination_reason,
        "stop_status": checkpoint.get("stop_status"),
        "last_month": checkpoint.get("last_month"),
        "observed_role": (checkpoint.get("stats") or {}).get("level"),
        "checks": acceptance["checks"],
        "full_48_months_validated": False,
        "promotion_score_or_billing_verified": False,
        "limits_notice": "Month/action/tool/time limits request interruption after observation; in-flight work may exist. Reported-token limit depends on provider reporting. These are not a provider billing cap.",
        "candidate_install_restored": False,
    }
    (output / "execution_smoke_acceptance.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument(
        "--allow-provider-charges",
        action="store_true",
        help="Explicit human approval is still required; this flag does not authorise an assistant by itself",
    )
    args = parser.parse_args(argv)
    if not args.allow_provider_charges:
        parser.error(
            "Live model calls incur provider charges; explicit approval is required before running this test"
        )
    try:
        result = asyncio.run(run_trial(args.candidate))
    except (ValueError, RuntimeError, OSError) as exc:
        print(
            json.dumps(
                {
                    "status": "trial_not_started_or_failed",
                    "error_type": type(exc).__name__,
                    "message": "Trial could not complete; inspect saved local diagnostics. Provider error text is not echoed.",
                },
                ensure_ascii=False,
            )
        )
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "minimum_execution_evidence_observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
