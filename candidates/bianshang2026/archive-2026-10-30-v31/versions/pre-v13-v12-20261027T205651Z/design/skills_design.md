# Review budgets and verified continuation

## Design and score

The published automated score is 80% mean quantitative outcome from three official runs of one version, 10% mean SKILL.md instruction quality, and 10% mean token efficiency. `competition_partial_score` is not the live-play input. Design documents support expert review for advancing teams; they do not earn the automated Skill-quality term. We do not self-award quality or expert scores.

One decision Skill integrates public observation, resource budgeting, risk response, productive development and review correction. It compares the best feasible alternative, rather than following a fixed promotion route. Cash, known obligations and observed deterioration are checked alongside energy. Projected promotions and bonuses are not treated as available resources. Capability, delivery and useful cooperation develop together; the policy does not compare their raw numerical magnitudes as interchangeable units.

Actual review feedback changes the hypothesis. Adverse performance calls for repairing the stated gap; favourable performance without promotion calls for reconsidering demonstrated scope and current opportunities; missing feedback remains uncertainty. Calendar dates do not confirm a review or promise advancement. Late decisions preserve a pending final review before judging remaining ending improvements.

## Memory and execution

The original five official MCP tools execute the game. The agent observes once, chooses one offered affordable action, executes once and verifies the result. Rejected actions are reconsidered with current choices. An uncertain dispatch is investigated instead of replayed. Official feedback, rather than fluent model narrative, supplies result evidence.

`review_memory.py` is a pure standard-library helper that processes supplied public observations and agent-owned memory. It retains up to six short feedback excerpts, marks truncation, records net changes and resets the role baseline. These are memory limits, not simulation rules. It does not infer review grades, promotion readiness or causal action rewards. `compare_public.py` remains an optional single-transition comparison. Both use only JSON input/output and neither writes files, accesses the simulator or selects actions. Agent execution without Python remains supported.

The local runner actually uses the submitted memory helper to provide compact continuation context, retaining one-shot public feedback across empty later event lists. A fresh observation is still required. Targeted public logs are used only for missing facts; there is no unconditional log dump on every continuation. An unresolved last action is identified with its actual receipt status, not assumed accepted or failed.

Outside the submitted Skill, the active local loop correlates requests, suppresses duplicate completions, rejects unrelated frames, bounds unproductive continuations, restores prior reported token totals and avoids recounting replayed tool IDs. It snapshots and fingerprints its own implementation for future resume checks. It neither replaces MCP nor intercepts an action before execution. These local safeguards do not automatically accompany the Skill ZIP into official evaluation.

## Evidence and limits

Historical feedback loss and an early financial elimination motivated memory preservation and cash checks. Old L5/L6 outcomes are development evidence, not scores for this revision or a hidden-rule source. No model-driven v12 result has been measured. Public net changes remain confounded across months and settlements. Model compliance, event judgement, promotion eligibility, actual context usage and three-run stability require authorised evaluation.

Format, isolated helper execution, bounded memory, completion correlation, resume usage, duplicate replay, interruption and version binding are verified without a model. Necessary verification must not be skipped for token efficiency. Token efficiency uses reported total tokens per survived month, including cached input; provider billing remains separate. Final video readiness is checked separately and still incomplete.
