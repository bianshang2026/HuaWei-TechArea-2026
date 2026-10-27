# Baseline review and optimisation (2026-10-15)

This is a debugging record of what earlier runs showed and what was changed. The figures below are observations from individual development runs. None of them is used as a rule in the Skills.

## What the ending report showed

The handbook lists the ending dimensions (career level, total wealth, health and dignity, professional skill, risk control, workplace network) but not how they are combined. The baseline run's ending report showed a quantitative score of 70.16 and a `competition_partial_score` of 49.11 (the published `quantitative_score × 0.7`). Professional skill, health and dignity, and risk control were close to full in that report; career level (the run ended at L5) and total wealth had the most room. A six-month review grade and the ending grade are different things.

## Public trajectory evidence

The baseline was promoted at months 6, 12, 24 and 42 and ended at L5. It stayed at L4 from month 24 to month 41: output and network stopped rising while skill kept increasing. After several main actions output and network showed no net gain. That could be a level-related plateau or settlement offsetting the gain; it cannot be attributed to a hidden mechanism. The old strategy kept repeating the same report, network and project routine, and did not correct course when the expected gain and the actual change disagreed.

Changes made: an actual-gain ledger, phase detection from the current event, preparation before each promotion window, an updated bottleneck hypothesis after every missed promotion, and a switch to a different evidence-backed route after repeated zero gains. Raw values of different statistics are not compared to find the weakest one. Survival stays a floor, but high-intensity work is no longer ruled out by habit, and safety statistics are no longer topped up without reason. Reaching L10 needs nine promotions, while eight six-month windows allow at most eight one-level promotions; L10 would need some other legal opportunity, so it cannot be promised.

## Calls and cost

The only non-empty usage report: input 61,363,416 tokens, of which 61,000,960 were cached; output 111,270; total 61,474,686. About 99.4% of input was cached. Cached tokens are a subset of input and must not be added again. The log gives no evidence that the 61M input was double-counted, but the provider's internal accounting cannot be verified independently. About 208 `observe` and 208 `take_action` calls were made; wrapper layers duplicate tool events, so audits must deduplicate by `tool_call_id`.

Changes made: shorter strategy text, no per-turn narration, shorter notes, no repeated handbook or Skill reads, while keeping the necessary `observe` calls. The savings still need to be measured; a prompt cannot hard-limit the model's internal reasoning or the framework's history length.

## Validation scope

Only local changes and tests that do not call the model were run for this round. No new paid game was started. This version has not been shown to beat 70.16 or to reach L10.

## New counterexample and changes in this round

A later run ended at month 24 at L1 with a quantitative score of 26.89 (grade E), with reviews C, C, D, C. Repeated report preparation in months 18 and 21 did not produce the expected output gain, and six of seven quarterly main actions were applications for a key project. The regression against the baseline is confirmed; a single cause is not, and the environment and data updates between the runs also limit the comparison.

This round added: whole-career comparison across time horizons, survival priority after a weak review, a standard-library actual-gain ledger, a check that requires new evidence before repeating a zero-gain action, and comparison of candidate ranges of final-score gain. When a range is uncertain it stays unknown. Zero visible gain does not prove zero hidden or delayed effect, and a cross-month net change is not treated as the effect of a single action. No new paid run has been made, so no score gain or survival guarantee is claimed.
