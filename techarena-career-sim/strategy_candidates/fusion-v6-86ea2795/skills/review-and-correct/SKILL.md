---
name: review-and-correct
description: Correct a contradicted career decision hypothesis after comparable zero gains, a missed promotion review, or a tool/calendar error, using public evidence only.
---

# Targeted correction

Use inside the existing career session and Agent. Load once on the first trigger and reuse; no extra agent, routine code ledger, or per-turn reflection loop is required. Program/file tool use may add model turns and tokens; keep it limited to quarterly decisions and correction triggers. The decision Skill's survival constraints remain active.

## Triggers

- Two comparable same-level attempts yield no visible gain in their stated target; compare actual before/after observations, not advertised effects.
- A review fails to promote after repeated investment in the assumed bottleneck.
- A declared tool name fails, a review date is inconsistent, or realized effects contradict the action's stated purpose.

Do not classify an accepted action as profitable by default. Do not call hidden risk reduction, delayed benefits, maintenance against documented loss, or cross-month settlement a proven zero. If evidence is missing, mark unknown and inspect the next public observation; do not invent a cause or access private data.

## Correct and test

1. Identify the observation, level/month, action, intended effect and realized effect. Distinguish isolated action changes from settlement or intervening events.
2. Revoke or narrow the contradicted hypothesis. A plateau does not establish a permanent cap; a missed review does not reveal a sufficient promotion threshold. Recheck Skill, Network, Output, risk, losses and timing together.
3. Compare two currently offered feasible alternatives and their costs. After repeated zero Output gains, do not repeat risky high-intensity work merely because Output is numerically smallest. Prefer a supported alternative or a different development route; preserve justified recovery and urgent risk mitigation. Repeat a stalled action only with new evidence of changed context, actual maintenance need or credible delayed benefit.
4. Choose one offered action and verify its result at the next observation. If the alternative also fails, revise again; do not endlessly alternate two unsupported recipes. Never restart a weak session.

For a calendar error, reviews are observed on entry to months6/12/.../48. Before that entry, prepare that window; after it settles, the next window is the next multiple of6, at most48. Month39 targets42, not39; after review48 no later window is assumed. Observation phase determines whether a boundary review has settled.

For an unknown tool, copy the actual registered declaration; do not try aliases. For an ambiguous action outcome, observe before retrying and follow the existing recovery limit.

## Compact trace

On a trigger, put a concise trace in the next action notes (within180 characters):
`CORRECT evidence=<observed fact>; revoke=<hypothesis>; change=<next intervention>; check=<next observation/review>`
Use factual short phrases, not full transcripts or invented numbers. This records a testable correction, not proof the correction works. Once checked, resume normal decision flow until a new trigger.

## Deterministic public-evidence checker

Use `scripts/public_guard.py` before quarterly spending and on correction triggers. It computes the next review from public timing, flags repeated comparable same-level zero target gains, checks offered high-intensity actions against the existing risk/buffer policy, and verifies registered tool spelling from public observations. Partial benefits are reported separately; cross-month/event/promotion changes and rejected actions do not prove zero gain. It does not know hidden promotion thresholds or intercept actions.

Local runner: the initial task supplies a session-specific `guard_feedback.json` path. Read that JSON with the available file/code tool once before quarterly spending, then refresh on correction triggers. Confirm session_id/month matches the current observation; revision distinguishes updated observations. The runner updates it automatically from public MCP events, so do not transcribe observations. Recent warnings are historical evidence; candidate_checks describe current offers. A read request is not proof of compliance. If stale/unavailable, do not loop on reads or assume checks passed.

Portable fallback (without the local runner): use the general code tool to save the actual public JSON observations to a small request file, then run `python <this-skill>/scripts/public_guard.py --request <request.json>`. Schema: `{"observation": <current public observe payload>, "history": [{"before": <public observe payload>, "after": <next public observe payload>, "choice": <offered integer>, "success": <actual boolean>}], "proposed_choice": <offered integer>}`. Include only the relevant recent comparable transitions; never invent missing history or fill unknown outcomes with success. No simulator imports, private files or API access are needed. This fallback requires explicit execution by the Agent; submission installation alone does not auto-run Python.

For offline diagnostics only: `python <this-skill>/scripts/public_guard.py --events <public-events.jsonl>`. These JSONL events are local logs, not a required cloud filesystem path.

When a check contradicts the proposed choice, choose a currently offered safer/productive alternative or cite a specific supported maintenance/other-benefit exception in the compact CORRECT trace. Never repeat risky zero-gain work merely because its advertised delta is large or because Output's raw number is smaller than Skill. Then inspect the actual outcome. A policy check cannot guarantee survival, promotion or score improvement.

## Incident memory and immediate story consequences

Preserve every publicly observed major blow-up. A later calm HR message is new warning evidence, not proof that organizational trust or the prior incident recovered. After a blow-up, avoid optional positive-risk high-intensity work; at the next feasible quarter prioritize offered Defuse and Lay low. A completed mitigation pair records a response, not a proven hidden-risk reset. High/critical warnings do not use the mild-risk one-route budget. Repeated severe warnings require reassessment even after earlier mitigation.

In a story there may be no Defuse choice. Compare the currently offered choices for immediate trust, exposure, delivery and long-term consequences; do not pretend an unavailable action exists or defer the entire problem to next quarter. For sensitive allegations separate directly observed facts from inferred motives, account for confidentiality and retaliation exposure, and compare the available reporting/response routes. Do not treat a professionally worded explanation or escalation as proof of a safe result; no story option is universally correct. Keep factual integrity, use only public evidence, and observe the actual consequence before continuing.

The program now flags a development main action while a feasible offered severe-risk mitigation is still pending, and remembers prior blow-ups even after a calm message. It remains feedback, not forced tool interception or a survival guarantee.

## Level-change correction

Treat `level_changed_replan` as a reason to reopen the development plan, not an instruction to spend more on the old bottleneck. Read `development_context` when present: its baseline and missed reviews belong to the current observed level, and its responsibility direction interprets the public handbook. Follow decision/references/level_planning.md for replanning. Preserve all incident/risk history. A high grade, capped-looking Output or large Skill number does not identify a sufficient gate. No remaining review means no further assumed promotion window. Consult feedback on a promotion as well as quarterly decisions; do not add per-turn reflection.
