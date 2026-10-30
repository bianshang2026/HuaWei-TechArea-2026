---
name: observer
description: Maintain a session-bound public-state ledger of realized gains, reviews and delayed effects.
---

# Observe actual outcomes

Read the public handbook once. Reuse one session; only create a game if none exists. Use public MCP observe before each action and after its result. Never inspect private datasets, simulator databases or hidden counters.

Identify phase from current_event and choices, not month alone. Copy exact integer choice IDs and explicit costs; missing values are unknown. Record level, month, Skill/Network/Output, Health/Dignity, wealth, energy, manager feedback and warning. Preserve the difference between a legal action and a beneficial action.

Use decision/scripts/decision_support.py as described in decision/references/ledger.md. Record the initial observation, then each observed action outcome with its actual success flag. The helper binds memory to the public session, calculates actual deltas, marks cross-month or promotion deltas confounded, and retains reviews and zero-gain contexts. All data passed to it must come from public tools. For a story outcome with delayed effects, retain a short hypothesis separately; absence of a visible gain does not prove no future benefit.

Check weak-review recovery before planning. Read the actual grade (C is weak, D very weak), not merely reassuring prose. Do not infer unknown thresholds from raw stat sizes. At a review, compare the preceding intervention and grade, level and warnings; record what needs to change before the next review. Quarter-end actions may occur after that month's review.

Explicit ending_score ends play, including eliminated outcomes. Empty choices without an ending require re-observation/log recovery. Ambiguous action outcome: inspect recent public logs, never blindly resend or start over. Keep compact ledger memory through context compression; do not repeatedly reread full histories.
