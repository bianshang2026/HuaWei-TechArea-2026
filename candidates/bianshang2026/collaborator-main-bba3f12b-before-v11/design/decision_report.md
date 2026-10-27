# Decision report

## Objective and method

Avoid elimination first; then pursue long-term level and wealth while keeping health, dignity, skill, network and output in balance. Candidates come only from the latest `observe`. Each one is judged on feasibility, immediate effect, delayed risk and value over the remaining months. Unknown consequences are kept as uncertainty and never treated as zero risk.

## Public information and in-run feedback relied on

- The public handbook: the ten levels, the visible statistics and their ranges, the published Energy costs and action effects, the salary schedule, the review grade meanings and the general failure directions.
- In-run feedback: review grades and manager feedback, warnings, the actual change in statistics after each action, and the recent logs.

No threshold, formula or event outcome from the development dataset is used as a rule.

## Typical decisions (design examples, not recorded trajectories)

When health is clearly low and Health recovery is offered, recovery comes first and high-intensity work is avoided. With 3 Energy left in a quarter, the agent spends it one action at a time, observing after each, across recovery, network or report preparation; no choice IDs are fixed in advance. When feedback points to legacy hidden risk, the 2-Energy Defuse legacy risk action is weighed against other survival needs. Before a six-month review the agent strengthens whichever of skill, network or output the feedback points to, without assuming promotion is guaranteed. Near month 48 it reduces investments that would only pay off after the run ends.

## Principal risks

- Repeated weak reviews: a C or D grade triggers a recovery plan before the next window, even when health is high.
- Accumulated hidden risk: warnings are acted on when they appear, even if no visible statistic changes.
- Finances and isolation: optional costs and choices that cut relationships are avoided when savings or network are low.
- Model behaviour: the agent may skip the helper or misread an outcome; notes and the ledger make this visible, but cannot prevent it.

## Generalisation beyond the development dataset

Every rule is stated in terms of public statistics, grades and warnings, not event names, wording or order. The helper compares actual observed changes rather than expected ones, so it adapts when action effects differ from earlier runs. When the evaluation data changes, the same checks still apply: legality of the offered choice, survival evidence, review recovery and avoidance of repeated zero-gain actions.

## Validation scope

Unit tests cover session reuse, rejection of unoffered choices, timeout recovery, explicit termination and step exhaustion. An offline smoke test runs the five tools against a real MCP server with a temporary database until the run ends. Its trivial lowest-cost policy is not the final strategy, and its ending says nothing about the Skills' score.

The full JiuwenSwarm strategy, its real token cost, its adaptability, its 48-month survival rate and its score all need live runs with a valid model configuration. Passing static validation does not establish strategic performance.
