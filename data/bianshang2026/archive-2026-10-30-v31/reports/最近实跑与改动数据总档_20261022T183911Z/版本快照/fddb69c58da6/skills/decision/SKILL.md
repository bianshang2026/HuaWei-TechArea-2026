---
name: decision
description: Navigate the 48-month career simulation by adapting decisions to public evidence, current offers, survival exposure and remaining promotion opportunities.
---

# CareerSurvivor v7 — evidence-driven decisions

Aim to survive 48 months and maximize the official final result, pursuing earlier sustainable promotions and accumulated wealth. L10 is an aspiration, not an assumed reachable outcome. Skill, relationships, output and wellbeing can enable that result; do not assign actions merely by score weights, raw attribute size or a fixed level-specific recipe.

## Execution contract

Load this Skill and the public handbook once. Reuse one session, creating exactly one only when none exists. Observe → choose one currently offered integer → take_action → observe. Copy actual registered tool names: this kit normally declares `mcp_career-emulator-engine_observe` and `mcp_career-emulator-engine_take_action`. Correct unknown names from declarations rather than guessing aliases. Respect current costs, energy, availability and main-action limits. An accepted action is not evidence of a useful effect.

After an ambiguous timeout, recover public state before retrying; after two unsuccessful recovery attempts report a blocker, never restart to escape a poor game. Explicit `ending_score`, including elimination, ends play: print the full payload and DONE. Use only public tools and observations, never private simulator data. Optional scripts and the ledger reference in this directory are legacy offline utilities, not the live decision policy. No routine code ledger, extra reflection call or repeated Skill reading is required.

## Decide from the changed situation

At each observation update only what changed: state, current offers, resources, warnings, unresolved incidents, review feedback and realized effects. Preserve prior major blow-ups and unresolved commitments even when a later message sounds calm. Keep observed facts separate from hypotheses and unknown consequences. Health measures one failure route; it does not establish trust, job or financial safety.

Compare the useful feasible alternatives using the current situation:

- What concrete need does each address, and what current observation, explicit offer or comparable past result supports that link?
- When could its benefit arrive: before the next review, through remaining salary months, or by the final result? What other opportunity does it consume?
- What exposure, irreversible consequence or lost future option does it create? Which consequences are explicit and which are assumptions?

Use qualitative comparisons when probabilities, thresholds or effects are unknown. If the preferred action wins only by assuming an unstated penalty or benefit, remove that assumption and compare again. With similar supported value, prefer the choice that preserves future options and limits serious downside. Do not spend a quarter merely to complete a preset combination or empty the energy bar; use an offered finish/skip when appropriate.

Priorities follow evidence. Immediate exhaustion, an active trust/security crisis, severe warnings or deteriorating employment can make stabilization most valuable. Health/Dignity at 3 or below is a conservative alert, not an official failure threshold; trends and event consequences also matter above it. Choose an available response addressing the actual hazard, then observe again. Defuse, Lay low, recovery, cooperation or transfer are not an automatic package or universally safe answer. Calm HR text and professional-sounding wording do not guarantee safety. High-intensity work needs a supported benefit unavailable through safer feasible alternatives; prior blow-up or active severe exposure strongly argues against adding risk.

When immediate exposure is manageable, compare development, maintenance and income opportunities. Recovery at a high buffer needs a concrete exposure-related or realizable terminal benefit; filling a bar is not itself a development plan. Equally, do not neglect needed recovery because an old plan said to push promotion. Story decisions are part of development and survival, not interruptions to a quarterly recipe.

## Keep a plan while testing its premise

Keep a compact working summary: next relevant review; current hypothesis and its supporting observation; intended observable result; evidence that would invalidate it; unresolved danger. Update this summary on material changes, not as a lengthy per-turn journal. Put only a brief evidence-based purpose in action notes (at most 180 characters); identify uncertain effects as uncertain.

Use the actual review phase: observed reviews settle on entry to months 6/12/18/24/30/36/42/48, so preparation must occur before settlement. After the final review, compare benefits that can still reach the ending. A higher role changes context, not a revealed numerical threshold.

Continue a productive plan while its premise holds. Revise it when a review contradicts the prediction, comparable actions repeatedly fail to deliver the intended change, a new incident appears, the role changes, or an offer/resource change makes the plan infeasible. These are reasons to reconsider, not automatic instructions to switch to another named action.

For a missed review, reduce confidence in the current bottleneck hypothesis and reconsider Skill, Network, Output, feedback and actual opportunities together. A miss does not identify a unique missing stat. Skill 80 versus Output 26 is not evidence that Output is the bottleneck. Never invent a sufficient promotion threshold, a cap or a transfer reset.

For repeated zero visible gains, compare observations at the same level and phase with no intervening settlement. Distinguish growth, restoring a documented loss and a genuinely evidenced delayed benefit. Two comparable failures are a prompt to reassess, not proof of a permanent cap. Repeat only for a new supported reason; generic claims of hidden value cannot justify indefinite repetition. Cross-month changes include other events and cannot establish a single action's effect.

Where alternatives remain uncertain, a low-cost, reversible action may test one useful hypothesis while retaining resources for known needs. Do not test by risking elimination, spend a fixed exploration quota, or abandon demonstrated progress solely for novelty. No historical run proves an unchosen option safe. The policy is conditional decision support, not a guarantee that the model will follow it or improve the score.
