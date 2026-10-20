# Decision report

## Objective and priority

Survive all 48 months, then improve level and wealth through promotion while preserving Health, Dignity, Skill, Network, and risk control. The supplied brief gives ending weights: level 30%, wealth 20%, Health plus Dignity 15%, Skill 15%, risk control 10%, Network 10%; early elimination is catastrophic. Public salary rises with level, and reviews/promotion windows occur every six months ([`rules.rst`](../../../_reference/official-docs/rules.rst)).

## Concrete decision examples

- If the feed says `你自求多福吧`, choose `Defuse legacy risk` with 2 energy and `Lay low and reduce risk` as the separate main action when offered, while protecting an immediately dangerous Health/Dignity level. This is a response to an observed warning, not a claim about a known risk threshold. Game 1 gave this HR line immediately before month-13 trust elimination ([`replay-game1.md`](../../../_reference/game1/replay-game1.md)).
- At calm risk with Output low, choose `Prepare report materials` if its exact offer shows Output +1 and Dignity +1. Use `High-intensity work` only under the skill's strict gate: the observed offer gives Output +2 but Health -1, Dignity -1, HiddenRisk +1 ([`observe-samples.json`](../../../_reference/game1/observe-samples.json)).
- For a discovered authorization hole that can expose another user's data, choose the option that remediates the hole before exposure. In game 1, accepting a later fix immediately preceded elimination, but causation is **HYPOTHESIS** because pre-existing risk was already high ([`replay-game1.md`](../../../_reference/game1/replay-game1.md)).
- After C/D, follow specific manager feedback and seek a completed, visible outcome before the next review. The baseline's L5/70.16 result shows promotion is possible, but neither it nor the L1 replay establishes exact promotion thresholds (brief section 2; [`optimization_report.md`](../../../_reference/teammate-baseline-solution/design/optimization_report.md)).

## Known tradeoffs

Risk reduction consumes quarterly opportunities and can lower Output/Skill growth. A false positive from HR wording may slow promotion. Story outcomes and review criteria are hidden, so conservative story choices can still fail. Plateau detection can mistake temporary settlement or offsets for a cap; the skill rechecks after level or stat changes. No score superiority is claimed without real runs.
