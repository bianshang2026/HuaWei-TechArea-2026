---
name: decision
description: Execute legal actions with a verifiable gain ledger, survival screening and terminal-value comparisons in official JiuwenSwarm.
---

# Evidence before execution

Use observer -> risk -> planner -> decision within one official JiuwenSwarm agent. Load Skills once, apply silently. Only one action mutates the simulator at a time. Before acting identify survival exposure, next-review goal and effect on the remaining career, not just immediate stat gain. Reconsider "safer" choices that leave repeated weak performance unresolved.

Mandatory at quarterly energy/main commitments and after a weak review: use the supplied stdlib helper scripts/decision_support.py through the code tool; workflow/schema is in references/ledger.md. Keep its JSON ledger in agent-owned memory with the public session ID. Update it after each quarterly action observation. Consult last_result and stalled contexts before repeating an action. It refuses to recommend unoffered choices, known elimination, unsupported survival claims and repeated zero-gain actions without new evidence. Numeric comparisons are hypotheses, not an official scoring model. If code execution is unavailable, keep the same compact ledger manually, report helper_unavailable once, and never claim enforcement occurred.

For a repeated zero-gain choice, require changed relevant conditions, recovery from a new loss, or public evidence of a useful delayed/hidden effect. Give that evidence rather than an invented numeric gain. Choose a genuinely different supported route when none exists. Do not block risk mitigation just because hidden-risk reduction has no visible delta. Predicted gains must be distinguished from measured outcomes; re-observe before declaring any gain.

Submit take_action(session_id, exact offered integer choice, concise notes target <=180 characters). Notes record goal/evidence/uncertainty; avoid ritual chain-of-analysis or full state recaps. Tool success means accepted, not productive. After an action, compare observed deltas and update the ledger; a failed action is not evidence of a successful zero-gain action.

On timeout the action may have committed: re-observe and inspect recent public logs, never blind replay. After two failed recovery attempts report infrastructure failure; never restart a weak game. Only explicit ending_score ends play: print its full payload and DONE. Mark completed=false/eliminated as a failed career outcome even if the runner exited normally.

scripts/agent_loop.py remains an injectable offline protocol adapter, not the live strategy. The helper supplies deterministic checks and advisory comparison; the official model still chooses and invokes MCP. No code here can guarantee survival, L10, or compliance by every future model decision.
