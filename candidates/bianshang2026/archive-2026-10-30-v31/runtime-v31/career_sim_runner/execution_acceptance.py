"""Read-only minimum execution evidence, never a strategy or score validator."""

import hashlib
import json
from pathlib import Path

from career_sim_runner.execution_evidence import ExecutionEvidence

PREFIX = "mcp_career-emulator-engine_"
REQUIRED_SKILLS = ("decision", "follow-through")


def _object(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    return value if isinstance(value, dict) else {}


def inspect_records(records, require_window_feedback=True):
    """Measure necessary visible paths; presence never proves semantic adherence."""
    observer = ExecutionEvidence()
    seen = set()
    skill_reads = set()
    before_game = set()
    game_started = False
    current = None
    fresh = False
    pending = {}
    nominal_spent = 0
    nominal_calls = []
    stale = []
    missing = []
    budget = []
    nominal_warned = False
    observation_serial = 0
    action_requests = 0
    matching_main_requests = 0
    malformed = 0
    for index, row in enumerate(records, 1):
        if not isinstance(row, dict):
            malformed += 1
            continue
        kind = row.get("kind")
        node = _object(row.get("payload"))
        node = _object(node.get("delta", node))
        call = _object(node.get("tool_call"))
        cid = node.get("tool_call_id") or call.get("tool_call_id")
        if not cid or (kind, cid) in seen:
            continue
        seen.add((kind, cid))
        old_exact = observer.state["main_actions_after_resource"]
        old_core = observer.state["main_actions_after_core_resource"]
        observer.feed(row)
        if (
            observer.state["main_actions_after_resource"] > old_exact
            or observer.state["main_actions_after_core_resource"] > old_core
        ):
            matching_main_requests += 1
        if kind == "tool_call":
            name = call.get("name")
            args = _object(call.get("arguments"))
            requested = None
            if name == "skill_tool" and args.get("skill_name") in REQUIRED_SKILLS:
                requested = args["skill_name"]
            elif name == "read_file":
                path = str(args.get("file_path") or "").replace("\\", "/").lower()
                requested = next(
                    (
                        s
                        for s in REQUIRED_SKILLS
                        if path.endswith("/" + s + "/skill.md")
                    ),
                    None,
                )
            if requested:
                skill_reads.add(requested)
                if not game_started:
                    before_game.add(requested)
            if name == PREFIX + "new_game":
                game_started = True
            if name != PREFIX + "take_action":
                continue
            action_requests += 1
            state = (current or {}).get("current_state") or {}
            point = {
                "event_index": index,
                "call_id": cid,
                "month": (state.get("time") or {}).get("current_month"),
                "last_visible_phase": ((current or {}).get("current_event") or {}).get(
                    "title"
                ),
            }
            if current is None:
                missing.append(point)
            elif not fresh:
                stale.append(point)
            offer = next(
                (
                    x
                    for x in (current or {}).get("choices", [])
                    if isinstance(x, dict) and x.get("choice") == args.get("choice")
                ),
                {},
            )
            cost = offer.get("energy_cost")
            if point["last_visible_phase"] == "Quarterly energy allocation" and type(
                cost
            ) in (int, float):
                pending[cid] = {
                    "cost": cost,
                    "point": point,
                    "serial": observation_serial,
                }
            fresh = False
        elif kind == "tool_result":
            name = node.get("tool_name", "")
            if not name.startswith(PREFIX):
                continue
            data = _object(_object(node.get("raw_output")).get("result"))
            proposal = pending.pop(cid, None)
            if (
                proposal
                and data.get("success") is True
                and proposal["serial"] == observation_serial
            ):
                nominal_spent += proposal["cost"]
                nominal_calls.append(cid)
                state = (current or {}).get("current_state") or {}
                available = (state.get("status") or {}).get("energy")
                if (
                    type(available) in (int, float)
                    and nominal_spent > available
                    and not nominal_warned
                ):
                    budget.append(
                        {
                            **proposal["point"],
                            "last_observed_energy": available,
                            "nominal_cost_using_old_menu": nominal_spent,
                            "accepted_request_ids": list(nominal_calls),
                            "actual_later_action_phase_confirmed": False,
                        }
                    )
                    nominal_warned = True
            if isinstance(data.get("current_state"), dict):
                current = data
                fresh = True
                observation_serial += 1
                nominal_spent = 0
                nominal_calls = []
                nominal_warned = False
    evidence = observer.snapshot()
    returns = evidence["returns"]
    plans = evidence.get("role_plan_requests") or {}
    mains = evidence["main_actions"]
    formal_reviews = len(plans.get("seen_reviews") or [])
    checks = {
        "visible_skill_read_requests_before_game": set(REQUIRED_SKILLS).issubset(
            before_game
        ),
        "current_state_before_each_action": action_requests > 0
        and not stale
        and not missing,
        "no_nominal_budget_or_phase_conflict": not budget,
        "plan_write_request_observed": plans.get("requests", 0) > 0,
        "quarterly_main_scope_observed": mains > 0,
        "matching_main_checkpoints": mains > 0 and matching_main_requests == mains,
        "formal_review_scope_observed": formal_reviews > 0,
        "review_check_returns_cover_observed_reviews": formal_reviews > 0
        and returns["review"] >= formal_reviews,
    }
    if require_window_feedback:
        checks["prior_window_feedback_observed"] = (
            evidence["resource_returns_with_window_history"] > 0
        )
    status = (
        "issues_detected"
        if stale or missing or budget
        else "minimum_evidence_present"
        if all(checks.values())
        else "insufficient_evidence"
    )
    return {
        "schema_version": 1,
        "status": status,
        "checks": checks,
        "action_requests": action_requests,
        "malformed_records": malformed,
        "skill_read_requests_observed": sorted(skill_reads),
        "skill_read_requests_before_game": sorted(before_game),
        "action_requests_without_new_state": stale,
        "action_requests_without_any_state": missing,
        "nominal_budget_or_phase_conflicts": budget,
        "main_requests_by_last_visible_phase": mains,
        "main_requests_with_exact_or_core_checkpoint": matching_main_requests,
        "formal_reviews_observed": formal_reviews,
        "helper_returns": returns,
        "plan_write_requests": plans.get("requests", 0),
        "window_history_required": require_window_feedback,
        "window_history_returns": evidence["resource_returns_with_window_history"],
        "adherence_guaranteed": False,
        "new_model_calls": 0,
        "new_simulator_actions": 0,
        "notice": "Visible requests do not prove successful reading, persistence, understanding or good choices. "
        "State freshness and old-menu budget conflicts are execution diagnostics, not confirmed later "
        "server actions. Missing calls do not prove tools were unavailable. Minimum evidence is not "
        "full-run validation, official approval, survival, promotion, score or billing verification.",
    }


def inspect_run(run_dir):
    run_dir = Path(run_dir).resolve()
    paths = sorted(run_dir.glob("events-*.jsonl"))
    if not paths:
        raise ValueError("No public events files in the supplied run directory")
    manifest_path = run_dir / "strategy_snapshot/manifest.json"
    manifest = (
        _object(manifest_path.read_text(encoding="utf-8"))
        if manifest_path.is_file()
        else {}
    )
    instruction = str(manifest.get("instruction") or "")
    records = []
    hashes = {}
    for path in paths:
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    records.append(json.loads(line))
                except ValueError:
                    records.append(None)
    report = inspect_records(
        records,
        require_window_feedback="window_memory" in instruction if manifest else True,
    )
    report.update(
        run_dir=str(run_dir),
        strategy_name=manifest.get("name"),
        source_sha256=hashes,
        event_files_read=len(paths),
        files_written=0,
        audit_source_sha256={
            name: hashlib.sha256(
                Path(__file__).with_name(name).read_bytes()
            ).hexdigest()
            for name in (
                "execution_acceptance.py",
                "execution_evidence.py",
                "plan_evidence.py",
            )
        },
    )
    if any(hashlib.sha256(p.read_bytes()).hexdigest() != hashes[p.name] for p in paths):
        raise RuntimeError(
            "Run changed while reading; repeat the audit on a stable snapshot"
        )
    return report
