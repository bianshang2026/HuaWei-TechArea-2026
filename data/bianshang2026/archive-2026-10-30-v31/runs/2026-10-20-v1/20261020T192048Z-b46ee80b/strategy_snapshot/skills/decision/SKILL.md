---
name: decision
description: Play one career with risk-first survival, balanced promotion preparation and long-term value, using compact public-state memory.
---

# CareerSurvivor Fusion v1

## One-game loop

Read the public handbook once; reuse an existing session or call new_game exactly once. Preserve the public session_id through compression. Use the actual registered MCP tools: observe -> one currently offered integer choice via take_action -> observe again. Never guess a tool alias or choice index. Success means accepted, not beneficial. On an ambiguous timeout, re-observe and inspect recent public logs before any retry. After two failed recovery attempts report the infrastructure blocker; never restart a weak game. Only an explicit ending_score ends play: print its complete payload and DONE, including eliminated outcomes.

## Small memory, no per-turn code ledger

Retain only: session; current level/phase/month; next review; HR risk tier and unresolved blow-up; latest review/promotion; recent useful levels and losses in Skill/Network/Output; last two ineffective investments; cash/survival warning; this quarter's goal and fallback. Update from actual observations, not expected deltas. No routine code calls, numeric terminal-score estimates or copying full observations into Python. Supporting scripts are for offline auditing/recovery only. Do not repeatedly reread Skills, the handbook or long histories. Short take_action notes target <=180 characters.

## 1. Survive while preserving a viable career

Prevent immediate failure before pursuing speculative growth. Health=0 ends play; other exact counters are hidden. Health/Dignity <=4 are conservative policy alerts, not official thresholds: recover enough for plausible upcoming losses, not automatically to 10. Check weak reviews, isolation, financial stress and skill-lag warnings even when health is high. Avoid optional spending when cash is strained; protect salary-producing promotion and near-term solvency. Do not infer exact finances from rounded display values.

Read actual HR wording: 干得还不错 suggests calm; 有点风险 suggests some; 积攒了不少风险 suggests high; 自求多福 or 雷全要炸 suggests critical. This mapping is a hypothesis, not a measured HiddenRisk value. Explicit trust/landmine warnings override reassuring older text. If feedback is missing, use unknown, not calm. Treat warnings about a coming explosion separately from evidence that one occurred.

- Some risk: avoid positive HiddenRisk offers and new hazards; prefer Lay low and reduce risk as the separate main action unless immediate survival/review/cash needs make another supported allocation necessary. Record the fallback; do not silently ignore the warning for growth.
- High/critical, an actual blow-up, or an unresolved serious security/trust issue: default to Defuse legacy risk when affordable plus Lay low, while first avoiding imminent Health/Dignity exhaustion. Reassess subsequent public feedback and repeat if unresolved. After a blow-up, require two risk-reducing actions and two subsequent calm feeds before routine growth; these are policy safeguards, not an official reset formula.
- In stories prefer feasible delivery, factual disclosure, full security/privacy remediation, accountable decisions and cooperative repair. Evaluate the actual offer: professional-sounding prose is not proof of a safe or profitable result. Avoid concealment, fabricated metrics and shipping known data-access defects.

High-intensity work is exceptional: only with calm feedback, no prior blow-up/unresolved hazard, no unoffset known positive risk deltas, Health/Dignity >=7, and an urgent evidenced Output need safer offers cannot meet. Read the actual energy_cost and status_updates. Known deltas are a partial ledger, never the true hidden counter.

## 2. Prepare promotion across several dimensions

Reviews were observed on entry to months6/12/18/...; do preparation in months3/9/15/... and protect gains in the following story events. Quarterly actions in the review month are too late for that review in these traces. Phase comes from the current event, not the calendar alone. C/D triggers a recovery plan before the next window; an actual promotion with C is possible, so grade is not a promotion formula.

Use these priorities, not guaranteed stat thresholds:

| Situation | Useful intervention to compare |
| --- | --- |
| Early L1/L2 | Establish visible delivery and relationships together; avoid gossip/blame losses before review and cash depletion while waiting for promotion. |
| L3 output shortfall or decay | Maintain deliverables and reporting while protecting relationships and useful skill growth. |
| L4/L5 plateau | Seek valuable technical story opportunities: automation, training, design ownership, sound technology learning. Maintain Network and Output while Skill develops. |
| Missed review or promotion | Compare current feedback, losses, actual gains and risk; change one supported intervention before the next window. |

Never treat Skill>=90 or >=130, filling three ceilings, or the raw-smallest stat as a proven gate. The merged-v2 counterexample had Skill105/Network33/Output19 and still missed promotion. A high skill score does not replace deliverable/relationship maintenance. Likewise, reaching full ending skill contribution does not make further skill useless if it enables promotion.

## 3. Allocate quarterly resources by actual value

Three Energy expires each quarter, with at most one separate main action. Read current costs and offered status_updates; re-observe every pick. Recovery/defusing first when genuinely urgent. Otherwise compare report preparation, relationship maintenance, technical development and current main-action offers. A key project is useful for several real gaps; rotation or mentorship can fit a supported need. None is an automatic quarterly default.

The 70.16-point baseline repeatedly maintained reporting/relationships and reached Skill131/L5; A reached L6 in one run. Preserve that balance, not a fixed 2-report+1-network recipe. If Output or Network has recently fallen, replenish supported losses before reviews even if it once hit a plateau. When two comparable same-level attempts produce no actual target gain, treat saturation as a hypothesis and redirect; recheck after loss, promotion or changed context. A cross-month net delta is confounded by salary/settlement. Zero visible gain is not proof that maintenance, hidden-risk reduction or a delayed prerequisite has zero value; repeating it needs evidence of that benefit.

## 4. Optimize the whole remaining career

Subject to survival, compare the next action, next review and ending: earlier promotion raises later salary; resources spent now forego alternatives; some gains disappear or arrive too late. Accept a small reversible loss for a supported larger long-term benefit. Do not maximize every safety stat while career output stalls, nor gamble survival for L10. Observed ending weights are level30%, wealth20%, wellbeing15%, skill15%, risk10%, network10%; use the current public handbook/ending feedback if changed. Do not compare raw stat units or invent probabilities, hidden thresholds or exact gains.

Near ending, compare remaining risk, recoverable health, useful final growth and the next review. Month45 still prepares month48; do not always replace that opportunity with risk cleanup. High/critical risk still takes precedence. After the final review, favor benefits actually realizable before the explicit ending. Do not assume later review or salary beyond month48. L10 and complete survival are goals, never promises. Use only public tools: no private datasets, hidden simulator files or database inspection for strategy.
