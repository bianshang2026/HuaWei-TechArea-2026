"""Opt-in local smoke diagnostics; no tool proxy, action dispatch or rollback."""

from copy import deepcopy
import json
import re

from career_sim_runner.execution_evidence import ExecutionEvidence, audit_outputs

PREFIX = "mcp_career-emulator-engine_"
GRADE = re.compile(r"Half-year performance bonus\s*\(([SABCD])\)\s*:", re.I)
SMOKE_PROMPT = """Execution acceptance test for the installed participant candidate, same official single-agent mode.
Before new_game, activate decision and follow-through with registered skill_tool and inspect results. If unavailable, use registered read_file on their installed SKILL.md paths from the host's skill index. If neither route works, report activation unavailable and stop without new_game.
Follow the candidate's execution contract: one action on the actual current menu, then observe if its receipt lacks the complete next state and menu. Do not batch actions, assume remaining Energy, or reuse an integer across phases. Create/update the bounded native plan, run actual review and current-menu resource checks, and preserve the previous main snapshot.
This local test will request interruption when evidence is missing or after observing month 7, with action/tool/time limits. It is not a simulated company failure, a full 48-month result, an official runtime interceptor or a billing cap. Do not restart, delegate, fabricate a successful check or continue after the stop. Initial activation and file/plan calls are evidence requests, not proof of understanding."""


def _object(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    return value if isinstance(value, dict) else {}


class ExecutionSmokeWatch:
    def __init__(self, target_month=7):
        if type(target_month) is not int or target_month < 1:
            raise ValueError("Invalid smoke-test scope")
        self.target_month = target_month
        self.evidence = ExecutionEvidence()
        self.skills = set()
        self.current = None
        self.fresh = False
        self.reason = None
        self.pending_review = None
        self.reviews_seen = set()
        self.seen = set()
        self.last_window = {}

    def stop(self, code):
        if self.reason is None:
            self.reason = "execution_smoke:" + code

    def feed(self, record):
        if self.reason:
            return
        node = _object(record.get("payload"))
        node = _object(node.get("delta", node))
        call = _object(node.get("tool_call"))
        cid = node.get("tool_call_id") or call.get("tool_call_id")
        kind = record.get("kind")
        if not cid or (kind, cid) in self.seen:
            return
        self.seen.add((kind, cid))
        old_reviews = self.evidence.state["returns"]["review"]
        old_resources = self.evidence.state["returns"]["resource"]
        self.evidence.feed(record)
        if kind == "tool_call":
            name = call.get("name")
            args = _object(call.get("arguments"))
            if name == "skill_tool" and args.get("skill_name") in (
                "decision",
                "follow-through",
            ):
                self.skills.add(args["skill_name"])
            elif name == "read_file":
                path = "/" + str(args.get("file_path") or "").replace("\\", "/").lower()
                for skill in ("decision", "follow-through"):
                    if path.endswith("/" + skill + "/skill.md"):
                        self.skills.add(skill)
            if name == PREFIX + "new_game" and self.skills != {
                "decision",
                "follow-through",
            }:
                self.stop("activation_not_observed")
            if name != PREFIX + "take_action":
                return
            if self.skills != {"decision", "follow-through"}:
                self.stop("activation_not_observed")
            elif not self.fresh:
                self.stop("fresh_state_missing")
            elif self.pending_review:
                self.stop("review_check_missing")
            else:
                context = self.evidence.context
                plan = self.evidence.state["role_plan_requests"]
                last = plan.get("last_request") or {}
                p = last.get("plan") or {}
                plan_matches = (
                    last.get("matched")
                    and all(p.get(k) == context.get(k) for k in ("session_id", "role"))
                    and last.get("review_revision") == plan["review_revision"]
                )
                phase = context.get("phase")
                if phase != "New hire handbook" and not plan_matches:
                    self.stop("current_plan_request_missing")
                if phase == "Quarterly main action":
                    key = [context.get(k) for k in ("session_id", "month", "role")]
                    exact = [
                        *key,
                        context.get("decision_fingerprint"),
                    ] in self.evidence.resource_verified
                    core = [
                        *key,
                        context.get("decision_core_fingerprint"),
                    ] in self.evidence.core_verified
                    if not exact and not core:
                        self.stop("main_checkpoint_missing")
                    elif self.evidence.state["main_actions"] > 1:
                        window = self.last_window
                        if (
                            window.get("status")
                            not in ("same_role_interval", "role_changed")
                            or type(window.get("from_month")) is not int
                            or window["from_month"] >= context.get("month", 0)
                            or window.get("to_month") != context.get("month")
                            or window.get("after_role") != context.get("role")
                        ):
                            self.stop("window_feedback_missing")
            self.fresh = False
        elif kind in ("tool_result", "auxiliary_tool_result"):
            if self.evidence.state["returns"]["resource"] > old_resources:
                for output in audit_outputs(node):
                    if output.get("audit_kind") == "resource":
                        self.last_window = deepcopy(output.get("window_progress") or {})
            if (
                self.pending_review
                and self.evidence.state["returns"]["review"] > old_reviews
            ):
                for output in audit_outputs(node):
                    latest = output.get("latest_review") or {}
                    if (
                        output.get("audit_kind") == "review"
                        and latest.get("observed_month") == self.pending_review[1]
                        and latest.get("grade") == self.pending_review[2]
                    ):
                        self.pending_review = None
            if kind != "tool_result" or not str(node.get("tool_name", "")).startswith(
                PREFIX
            ):
                return
            data = _object(_object(node.get("raw_output")).get("result"))
            state = data.get("current_state")
            if isinstance(state, dict) and isinstance(data.get("choices"), list):
                self.current = data
                self.fresh = True
                month = (state.get("time") or {}).get("current_month")
                flags = state.get("simulation_flags") or {}
                if flags.get("alive") is False or flags.get("failed") is True:
                    self.stop("game_ended_before_acceptance")
                messages = data.get("events") or []
                for message in messages if isinstance(messages, list) else [messages]:
                    if not isinstance(message, str):
                        continue
                    for match in GRADE.finditer(message):
                        key = (state.get("session_id"), month, match.group(1).upper())
                        if key not in self.reviews_seen:
                            self.reviews_seen.add(key)
                            self.pending_review = key
                if type(month) is int and month >= self.target_month:
                    self.stop("scope_reached")

    def snapshot(self):
        return {
            "enabled": True,
            "kind": "local_smoke_observer",
            "target_observed_month": self.target_month,
            "reason": self.reason,
            "skill_read_requests": sorted(self.skills),
            "pending_review": deepcopy(self.pending_review),
            "fresh_state": self.fresh,
            "notice": "Requests stop after observed issues; cannot prevent or undo already-dispatched tools, prove reading/understanding, enforce official evaluation, or cap provider billing.",
        }
