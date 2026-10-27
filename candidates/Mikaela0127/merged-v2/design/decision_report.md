# Decision report

Evidence comes from public observations in local runs (engine 1.0.5, DeepSeek V4.1 Flash): six games of three earlier proposals plus earlier baseline runs. Items marked HYPOTHESIS are patterns, not confirmed rules.

## One gate stat per level

A per-review analysis of 42 reviews in six games (plus 7 in a seventh) found that one stat separates promoted from not-promoted reviews at each level: L1 Network>=3 and Output>=3, L2 Network>=6, L3 Output>=16, L4 Skill>=90, L5 Skill>=130. The review is settled on entry to the review month, before that month's quarterly actions, so the preparation quarter is months 3, 9, 15, ... C reviews were still promoted.

An earlier version assumed all three stats had to reach their level ceiling and, at L4, pushed Skill while neglecting Output. Its L4->L5 promotion still waited for Skill 90; the ceiling rule was wrong, but the Skill focus was right.

At L4 about 90% of Skill growth came from story choices (technical work, training, automation); `Skill learning` gives +1 for 2 energy. The skill therefore steers story choices toward technical depth.

## Why promotion speed matters most

The local ending score (fitted exactly on 24 public data points) gives 3 points per level and up to 20 points for wealth, which saturates at 80. Salary rises steeply with level (L5 1.0 per month, L7 2.3, L10 9.1), so each earlier promotion raises both terms.

## Hidden risk

`High-intensity work` shows HiddenRisk +1; `Defuse legacy risk` and `Lay low` show -1. Two blow-ups eliminate the run. The HR line changes tier in step with these actions (HYPOTHESIS: it is a risk gauge). Two games ended with risk raw value 5 and lost 5 points, one of them after a single clean-up quarter, so the quarters of months 45 and 48 always clear risk. Story choices that preceded risk jumps (partial code review, shortcut hotfix) are listed in the skill.

## Wealth

One game was eliminated as "Broke" at month 12: no promotion at month 6, L1 salary 0.3, a C review penalty and small story costs kept wealth near 0.

## Main risks

Ceilings are inferred from five games; the cloud evaluation may use different data. Pushing Skill with Skill learning costs Health, which the survival gate must catch.
