# Skill and agent design

## Structure

The official entry point is `python -m career_sim_runner play --submission solution`; there is no custom model loop. JiuwenSwarm loads the manifest instruction into the agent identity and then loads four Skills: observer, risk, planner and decision. A single agent applies them in sequence and submits one action at a time to the same session, so no two writes can race.

- **observer** produces the visible state and the exact offered choices.
- **risk** produces feasibility, the risk evidence and what is still unknown.
- **planner** produces the quarterly goal and the preparation for the next six-month review.
- **decision** combines these into one choice with short notes, then calls the MCP tool.

After every action the agent observes again. Whether the current step is a story event, a quarterly Energy phase or a main action is read from the current event and choices, not from the month number.

## Constraints

The public MCP tools `new_game`, `observe`, `take_action`, `show_employee_handbook` and `check_latest_logs` are the only sources of state for the strategy. An active game is never restarted. Datasets, hidden counters and the simulator database are never read.

The published structure is used as given: 3 Energy per quarter with no carry-over, at most one main action per quarter, a review and promotion window every six months, and 48 months in total. Health, dignity, skill, network, output and wealth all need to stay balanced; pushing a single statistic does not replace long-term survival. Treating Health or Dignity at 3 or below as an alert is this design's own safety margin, not a published failure threshold.

## Recovery and audit

When a call fails or times out, the agent first observes and reads the recent logs. A timed-out action may already have been committed, so it is never blindly replayed. After two failed recovery attempts the agent reports an infrastructure problem. Only an explicit `ending_score` confirms the end of a run; the agent then prints the full result and DONE.

## Sources and discrepancies

The strategy relies on the public employee handbook, which gives the 0–10 range for Health and Dignity, the quarterly budget and the boundary of hidden information. Bonus values are not hard-coded; the agent checks them at run time against the MCP handbook and the feedback it receives.

## Whole-career objective and executable gain checks

Survival is a constraint; within it, the agent compares the net value of each option over the rest of the career. High health does not mean the agent can absorb weak reviews, and a promotion window should not be sacrificed for full health or a single statistic gain. Each comparison covers three horizons (now, the next review, the ending) and includes salary after promotion, opportunity cost, reversibility and uncertainty. Without credible numbers the agent does not invent probabilities, hidden weights or thresholds.

`skills/decision/scripts/decision_support.py` is a standard-library helper submitted with the Skill and called through the official agent's code tool. It stores a session ledger built only from public observations, computes the actual change after each action, marks cross-month changes as confounded, records weak reviews, and checks each candidate for legality, survival evidence and earlier zero-gain history. It can rank evidence-backed ranges of net final-score gain, but those ranges are the model's hypotheses, not an official formula. It does not intercept MCP calls. If the code tool is unavailable, the agent says so and keeps the same ledger by hand, without claiming that the checks were enforced. How often the helper is actually used, and its effect on scores, must be measured in new runs.
