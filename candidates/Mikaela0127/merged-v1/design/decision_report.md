# Decision report

Evidence comes from public observations in local runs (engine 1.0.5, DeepSeek V4.1 Flash): six games of three earlier proposals plus earlier baseline runs. Items marked HYPOTHESIS are patterns, not confirmed rules.

## Level ceilings drive promotion

In five full games the displayed Skill/Network/Output stopped rising at the same values per level (L1 9/3/3, L2 ~21/7/6, L3 ~42/21/16, L4 Network 36 / Output 26). Promotions happened at the first six-month review after all three reached the ceiling. At L4, Network and Output capped early and the agents waited 12-24 months; promotion came only once Skill reached about 94-107 (no promotion at 84-86). C reviews were still promoted, so the grade alone is not the gate.

Decision: buy only uncapped stats; at L4 push Skill with rotation and Skill learning. Earlier proposals kept buying capped Output at L4.

## Why promotion speed matters most

The local ending score (fitted exactly on 24 public data points) gives 3 points per level and up to 20 points for wealth, which saturates at 80. Salary rises steeply with level (L5 1.0 per month, L7 2.3, L10 9.1), so each earlier promotion raises both terms.

## Hidden risk

`High-intensity work` shows HiddenRisk +1; `Defuse legacy risk` and `Lay low` show -1. Two blow-ups eliminate the run. The HR line changes tier in step with these actions (HYPOTHESIS: it is a risk gauge). A game that ended with risk raw value 5 lost 5 points, so the last quarters clear any remaining risk.

## Wealth

One game was eliminated as "Broke" at month 12: no promotion at month 6, L1 salary 0.3, a C review penalty and small story costs kept wealth near 0.

## Main risks

Ceilings are inferred from five games; the cloud evaluation may use different data. Pushing Skill with Skill learning costs Health, which the survival gate must catch.
