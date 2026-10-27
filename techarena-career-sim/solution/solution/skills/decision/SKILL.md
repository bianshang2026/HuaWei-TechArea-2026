---
name: decision
description: Execute offered actions after lightweight legality, risk-budget and realized-gain checks.
---

# Execute one verified action

Apply observer, risk and planner silently. At quarterly entry use update and policy_checks from scripts/decision_support.py; details in references/ledger.md. This path requires no invented probabilities or numeric terminal-score ranges. The older compare function is optional for genuinely evidence-backed numerical scenarios, never a prerequisite for acting.

Before each commitment check: offered integer ID, explicit Energy affordability, survival buffers, unresolved risk and reserved mitigation budget, last same-context actual gain, and current review goal. Compare the best two feasible options qualitatively; give one compact evidence-based reason. policy_checks flags hazards but does not replace judgement or invoke MCP.

Call take_action with the exact session_id/choice and notes <=180 characters. Example note structure: “risk warning -> reserve 2 for defuse; use 1 on health; verify next feedback.” Never claim a gain before observing it. Update the ledger after every quarterly action. For hidden mitigation, verify later warnings rather than demanding a visible stat gain.

After timeout observe and check latest public logs before replay; never blindly duplicate a potentially committed action. After two unsuccessful recovery attempts report infrastructure failure. Never reset an unfavourable career. Only explicit ending_score terminates play; print full payload and DONE. completed=false/outcome=eliminated is a failed career even when the process exits zero.
