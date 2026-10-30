---
name: observer
description: Extract the latest public career state, legal choices and realized action outcomes before each decision.
---

# Public-state observer

Read the public handbook once. Create one session only when none exists; preserve it after context compression. Each turn call observe for current_state, current_event, choices, events/warning and ending_score. Never inspect private datasets, simulator databases or hidden counters for strategy.

Recognize initialization/story/energy/main phases from the event and offered options, not month alone. Copy exact integer choice ids and any explicit costs/requirements; missing values are unknown, not zero. Never hardcode a choice number or assume a previous offer remains valid.

Keep a compact rolling ledger: month, phase, level, visible stats, last chosen action, realized changes, unresolved warnings, next review and current bottleneck hypothesis. Compare before/after observations. A month boundary can also apply salary, settlement and other effects: label such deltas confounded rather than attributing all changes to the action.

Track repeated zero marginal gains at unchanged level as possible saturation, not a proven universal cap. Recheck after promotion or different feedback. Prepare decisions before the review actually occurs; a quarter-end action may occur after that month's review, as the baseline public trace demonstrates.

An explicit ending_score ends the loop. Empty options without an ending require observation/log recovery. Never restart a weak run. On uncertain action success, re-observe and read recent logs before any retry.
