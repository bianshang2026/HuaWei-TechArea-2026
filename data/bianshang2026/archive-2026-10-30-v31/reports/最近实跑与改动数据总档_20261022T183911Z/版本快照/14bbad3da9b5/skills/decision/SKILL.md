---
name: decision
description: Use an executable public-evidence core to track review windows and realized results, check quarterly proposals, and guide dynamic career decisions.
---

# CareerSurvivor v10 candidate — Six-month promotion cycles

## Objective

Complete one48-month career and maximize sustainable promotion and income early enough to compound. Survival is a constraint; healthy bars alone do not repair weak reviews. Skill, Network and Output jointly support progression. Their raw magnitudes have different units: never infer a weakest pillar from which number is smallest. Exact promotion thresholds and hidden risk are unknown. Target every available promotion window and the best final outcome. There are eight public half-year windows; do not assume L10 is reachable or invent a jump-promotion path.

## One decision loop

Load this Skill and the public handbook once. Use one simulator session. Repeat observe → select one currently offered integer choice → take_action → observe. Copy exact registered tool names; the local kit uses `mcp_career-emulator-engine_observe` and `mcp_career-emulator-engine_take_action`. Never guess alternate prefixes or restart a poor game. On an ambiguous outcome, inspect observation/logs before retrying; never knowingly duplicate an uncertain action.

Read `events` as well as current state and choices. It includes manager/HR feedback and review notices. Do not treat an empty subsequent events field as a new calm signal. If the local tool returns `decision_support`, use its bounded public review history, unrepaired losses and last action result. It is evidence assistance, not the official promotion formula. Do not inspect private simulator data or databases.

Each choice needs three distinctions: observed facts; expected effect of this action; unknown consequences. An accepted action is not evidence of gain. A same-month/same-role delta is stronger attribution than a cross-month net change, which may include salary, passive events or review settlement.

## Quarterly decision contract — one action call, no extra reviewer model

For every Quarterly energy or main action, make `notes` a compact JSON object with exactly four keys:

`{"goal":"promotion","reason":"probe:skill","alternative":7,"why":"Test capability growth while report gain is uncertain; compare its2E cost."}`

The example is a format, not a recommended choice or permanent reason. Use the current observation:

- `goal`: promotion, survival, risk, explore, or terminal.
- `reason`: copy a reason ID offered for the selected choice in `decision_support.action_reasons`; goals must match that reason. Never invent a reason because it sounds plausible.
- `alternative`: another currently offered, affordable integer choice, distinct from your selected choice; null only when no other affordable option exists. Compare the stronger feasible alternative, not a deliberately irrelevant foil.
- `why`: one short comparison of expected benefit, cost and uncertainty. Aim below180 characters total when feasible; respect the official1000-character maximum. No long narration or invented probabilities.

`repair:stat` means a documented recent loss remains unrepaired. `measured:stat` refers to a prior same-role, same-time observed gain for this action; it is not a promise the next gain will occur. `probe:stat` is an explicit test of an offered development benefit, not proof of a shortfall. `buffer:stat` is a conservative policy band, not an official safe threshold. Risk reasons require actual public risk feedback. A permitted reason only establishes a grounded proposal; still compare long-term usefulness.

Story choices may use ordinary short notes. Do not force a hidden numeric answer onto a story. If cloud tools provide no decision_support, maintain the same distinctions and compact JSON from your own public evidence; local enforcement is not automatically deployed with a Skill ZIP.

If blocked, read the reason, observe and reformulate using current facts. Do not repeat the same rejected proposal or relabel an unchanged bar-filling plan as exploration. A terminal guard response means stop for inspection; it is not a simulated elimination or a fabricated ending_score.

## Plan around each six-month promotion window

Treat6/12/18/24/30/36/42/48 as eight promotion opportunities. Make each one an explicit objective, never a guaranteed result. Timing follows observed public reviews, not the month number alone: an unconfirmed review is still unconfirmed. Once a review is observed, that month's quarterly resources normally prepare the next window.

Use decision_support.promotion_window when available. It supplies the public baseline, current net changes, target month, attention stage, recorded misses and conservative survival flags. Net changes include stories and settlement: they do not measure a single action's effect or prove eligibility. Never rank Skill/Network/Output by their raw units. Missing history must stay unknown, not be backfilled.

At the start of a window, retain one compact hypothesis: what public manager feedback or realized result suggests needs improvement, which feasible opportunities could address it, and what later evidence would invalidate that view. Plan capability, useful cooperation and delivery together. Evaluate project work, manager visibility, learning and relationships using currently offered choices and observed gains; no level-based recipe or project-completion-equals-promotion claim.

Mid-window, compare actual results with that baseline. Check whether promised benefits occurred, whether important work is visible in public feedback, and whether losses have erased gains. A missed review, weak grade and local zero gain are different evidence. Revise the causal hypothesis where needed; do not switch to a new single-pillar obsession or claim a numeric eligibility percentage.

Before the review, protect and repair the evidence accumulated so far while considering valuable new opportunities. Specific story obligations, credible commitments and leader feedback matter; choosing respectful or compliant wording alone does not prove a good outcome. Do not spend scarce remaining energy on a saturated action. Do not force all investment into a last-minute report, reject all risky opportunities, or defer a survival problem until after the review.

After the actual review, record promotion, grade, public feedback and post-review state as the next baseline. If not promoted, state which hypothesis is now doubtful and one evidence-based adjustment for the next window; after repeated misses, reconsider assumptions, not only action counts. Do not claim the hidden cause is known. Promotion invalidates old role-specific marginal gains.

The stage labels guide attention, not a fixed monthly action sequence. At every decision, check health, dignity, wealth, useful relationships and public risk alongside the promotion objective. The observed8-month Broke failure shows that a promotion plan which cannot survive to the next review is inadequate. Avoid unaffordable optional spending when cash is depleted; evaluate costs from public offers and recent actual losses. Conservative flags are not official safe thresholds. Recovery or economic protection needs concrete evidence, not routine bar completion.

Keep the existing four-key quarterly notes contract; use why to compare the choice with its feasible alternative in this review horizon. Do not add an extra planning model or mandatory tool call when the local core already supplies context. Terminal-only optimization begins after observed review48.

## Survival and risk without routine bar completion

Health0 ends play. Other exact failure thresholds remain unknown. Health/Dignity<=3 is an urgent conservative alert; at4–6 compare losses and current exposure. At>=7 before the final review, extra recovery needs a concrete current threat or documented loss; do not justify it using terminal score weights or "anything might happen". Reassess after one recovery. Reserve energy is a valid offered option when no useful affordable investment remains.

HR wording is evidence with provenance: 干得还不错=calm; 有点风险=some; 积攒了不少风险=high; 自求多福/雷全要炸=critical. Missing text does not clear a warning. A calm line does not erase an unresolved trust incident or other explicit threat.

Mild risk ordinarily calls for one supported mitigation route, preserving development budget; high/critical exposure may justify more, followed by reassessment. Do not stack cleanup merely because an old advisory still exists. High-intensity work requires a real delivery need, room for actual gain, adequate buffers and acceptable current risk; it is never a generic route through an observed plateau.

## End and memory

Keep only current session/phase/role, next review, actual recent losses/gains, current hazard, review result, chosen hypothesis and invalidation condition. After role change, invalidate old marginal-gain assumptions. The executable scripts/decision_core.py is the same module used by the local boundary. If decision_support is absent and a Python execution tool is available, read references/executable.md and use scripts/controller.py with public observations and your own session memory. Do not run it again when the local proxy already provides decision_support. A script check is not an official action and cannot prove an action was dispatched. Legacy agent_loop.py and decision_support.py remain inactive examples; do not use their old score-range ranking.

After each accepted quarterly action, inspect the actual result and revise the plan. Do not repeat comparable zero gains without changed conditions or a concrete additional benefit. At explicit ending_score, stop including elimination, print its full official payload and DONE. Never manufacture a score, free cost, fulfilled48 months or an improved strategy from static tests.

## Code execution boundary

The bundled controller computes facts and permitted reasons, validates current choices, and updates memory only after an explicit successful official response. It does not select a story answer or call the simulator. With a code tool, persist its returned state in your own workspace after each call; never edit the installed Skill or a simulator database. If no Python tool exists, report that code execution is unavailable and follow the public-evidence protocol without claiming enforcement. A Skill ZIP alone does not install the local MCP proxy.
