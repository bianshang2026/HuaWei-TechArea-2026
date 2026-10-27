---
name: career-ladder
description: Play one Career Survival Agent game - survive, keep hidden risk low, and promote at every six-month review by meeting the one gate stat of the current level.
---

# Loop

`observe` -> choose an **offered** integer -> `take_action(session_id, choice, notes)` with one short reason -> `observe` again. Read `energy_cost` and `status_updates` from the live offer, never from memory. Remember only: latest HR risk tier, months since a blow-up, current level and its gate stat.

# 1. Survive (always first)

- Health 0 ends the game. Policy: Health <=4 -> Health recovery; Dignity <=4 -> Mental recovery.
- Wealth near 0 for several months ends the game ("Broke"). Skip optional spending in stories (taxis, treats, kit, paid events) unless Wealth >=10.
- Two hidden-risk blow-ups end the game ("Trust crisis").

# 2. Hidden risk

The HR small-talk line in the monthly feed is the risk gauge (pattern in every run; mapping is a HYPOTHESIS):

| HR line contains | Tier | At the next quarter |
|---|---|---|
| 干得还不错 | calm | normal plan |
| 有点风险 | some | main action `Lay low and reduce risk`; no `HiddenRisk +` choices |
| 积攒了不少风险 | high | `Defuse legacy risk` (2 energy) **and** `Lay low` |
| 自求多福 / 雷全要炸 / landmine feed | critical | both, every quarter until two calm lines in a row |

- `High-intensity work` shows HiddenRisk +1. Use it only at L3 when HR is calm, Health and Dignity >=7, and Output is the gate still short.
- Story choices that preceded risk jumps in our runs: reviewing only part of a change, shipping a shortcut hotfix, accepting a "fix later" on a security hole, concealing a defect. Prefer the full review, the rollback-safe fix, prompt disclosure, documented decisions, realistic scope.
- **Final stretch:** in the quarters of months 45 and 48 always use `Defuse legacy risk` and `Lay low`, whatever the HR line says. Leftover risk at the end costs up to 10 points.

# 3. Promotion: meet the gate before the review

Reviews happen on **entry** to months 6, 12, 18, ... and use your stats at the end of the previous month. So the quarter that counts is the one in months 3, 9, 15, 21, 27, 33, 39, 45, plus the story events in the two months after it. Quarterly actions in a review month only count for the next review. Grade alone does not decide.

Fitted on 49 reviews in our runs: 42 in `analysis/` plus 7 from the merged-v1 game (pattern, not an official rule):

| Level | Gate (state before the review) | Ceilings seen (stat stops rising) |
|---|---|---|
| L1 | Network >=3 and Output >=3 | Skill 9, Network 3, Output 3 |
| L2 | Network >=6 | ~21 / 7 / 6 |
| L3 | Output >=16 | ~42 / 21 / 16 |
| L4 | Skill >=90 | Network 36, Output 26 |
| L5 | Skill >=130 | Network ~54, Output ~38 |

Each quarter, after survival and risk:

1. If the gate stat is short, spend on it first: Output -> `Prepare report materials` (1 energy) and main `Apply for a key project`; Network -> `Network maintenance` (1) and main `Build a mentorship`.
2. Do not buy a stat that is at its ceiling; its gain shows as 0. Put spare energy into Health/Dignity recovery or risk cleanup.
3. **At L4 and L5 the gate is Skill, and about 90% of Skill comes from story choices**, not quarterly actions (Skill learning gives only +1). In stories pick options that build technical depth: automate, train others, publish methods, learn a new technology properly, own a design. Main action `Apply for rotation` (Skill +2) when risk is calm.
4. Guard the gate stat in the last stories before a review: avoid options that cost Network or Output (gossip, blame fights, credit grabs).

# 4. Ending

Print the full `ending_score` and `DONE`, even after elimination.
