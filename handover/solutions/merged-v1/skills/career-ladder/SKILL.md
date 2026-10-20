---
name: career-ladder
description: Play one Career Survival Agent game - survive, keep hidden risk low, and promote at every six-month window by filling the stats that have not yet hit their level ceiling.
---

# Loop

`observe` -> choose an **offered** integer -> `take_action(session_id, choice, notes)` with one short reason -> `observe` again. Read `energy_cost` and `status_updates` from the live offer, never from memory. Remember only: latest HR risk tier, months since a blow-up, last review grade, and which stats stopped rising at this level.

# 1. Survive (always first)

- Health 0 ends the game. Policy: Health <=4 -> Health recovery; Dignity <=4 -> Mental recovery.
- Wealth near 0 for several months ends the game ("Broke"). When Wealth <2, avoid story options that spend money.
- Two hidden-risk blow-ups end the game ("Trust crisis").

# 2. Hidden risk

The HR small-talk line in the monthly feed is the risk gauge (pattern seen in every run; exact mapping is a HYPOTHESIS):

| HR line contains | Tier | Do at the next quarter |
|---|---|---|
| 干得还不错 | calm | normal growth |
| 有点风险 | some | main action `Lay low and reduce risk`; no `HiddenRisk +` choices |
| 积攒了不少风险 | high | `Defuse legacy risk` (2 energy) **and** `Lay low` |
| 自求多福 / 雷全要炸 / landmine feed | critical | both, every quarter until two calm lines in a row |

- `High-intensity work` adds HiddenRisk +1 (shown in its offer). Use it only when HR is calm, Health and Dignity >=7, no blow-up in the last 12 months, and Output is the one stat still short of its ceiling.
- Story events: prefer honest disclosure, realistic scope and dates, fixing security/data holes now, documented decisions, fair credit. Avoid concealment, fake metrics, blame shifting, "fix it later" on a security hole.
- **Final stretch:** from month 42, if any HR line since month 36 was not calm, use `Defuse` + `Lay low` each remaining quarter. Leftover risk at the end costs score.

# 3. Promotion: fill the ceilings

Observed in 5 full games (evidence, not official rules): at each level, Skill, Network and Output stop rising at a ceiling, and promotion came at the first six-month review (months 6, 12, 18, ...) after all three reached it. Review grade alone does not decide (C reviews were promoted).

| Level | Skill | Network | Output |
|---|---|---|---|
| L1 | 9 | 3 | 3 |
| L2 | ~21 | ~7 | ~6 |
| L3 | ~42 | ~21 | ~16 |
| L4 | **needs ~90+** (no ceiling seen) | 36 | 26 |
| L5 | ~130 (one L6 promotion seen) | ~54 | ~38 |

Each quarter (3 energy + 1 main action), when survival and risk allow:

1. Find stats **below** this level's ceiling. A stat that has not risen for two quarters is capped: stop buying it.
2. Spend energy only on uncapped stats: Output -> `Prepare report materials` (1); Network -> `Network maintenance` (1); Skill -> `Skill learning` (2, Health -1, only if Health >=6).
3. Main action: all three short -> `Apply for a key project`; Skill short -> `Apply for rotation` (Skill +2); Network short -> `Build a mentorship`; Output short -> `Report results to your manager`.
4. **At L4, Network and Output cap early; Skill is the gate.** Put every spare point into Skill (rotation + Skill learning) until about 90+.
5. In the quarter that ends at a review month, finish filling the last short stat; this is when promotion is decided.
6. After a C/D review with no promotion, compare stats with the table and fix the shortest one; do not repeat a recipe that gave zero gain.

If all stats are capped and risk is calm, use spare energy on Health/Dignity recovery to keep a buffer.

# 4. Ending

Print the full `ending_score` and `DONE`, even after elimination.
