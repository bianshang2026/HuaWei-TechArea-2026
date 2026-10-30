# CareerSurvivor v11: local evaluation

For: bianshang. Prepared 27 October 2026, before the first score release (cutoff 24:00 UK).

## Summary

v11 was played twice on the same setup as our other candidates. Both games ended in elimination at
L1, after about 20 months, with a trust crisis (a second major blow-up). Scores were 17.41 and 17.23.
The single-Skill candidate `career-survival-v2` scored a mean of 64.23 over four games on the same
setup, with no eliminations. We recommend submitting v2 tonight and treating v11's risk handling
as the first thing to fix.

## What was tested

- Source: `techarena-career-sim/solution/` on `main` (v11, commit ecf91df), copied unchanged.
- Kit: official runner at 00b084a, engine 1.0.6, data 1.0.8, JiuwenSwarm 0.2.4b3, single-agent mode.
- Model: DeepSeek V4.1 Flash through our own key (the organisers allow other sources for local
  testing; official scoring uses deepseek-v4-flash through OpenRouter, so absolute numbers may differ).
- Runner: `handover/tools/run_games.sh`, two games in sequence, one JiuwenSwarm instance.

## Results

| Version | Game | Outcome | Months | Score | Level | Review grades | Input tokens |
|---|---|---|---|---|---|---|---|
| v11 | 1 | eliminated (trust crisis) | 23 | 17.41 | L1 | C, C, D | 14.1M |
| v11 | 2 | eliminated (trust crisis) | 20 | 17.23 | L1 | C, C, D | 11.4M |
| v2 | 1–4 | completed | 48 | 67.87, 68.41, 53.73, 66.91 | L5, L5, L4, L5 | first review C in all | 37.3–37.9M |

There were no tool errors in either v11 game: every `take_action` succeeded, and the runs ended on
the simulator's own failure condition. Apart from the game tools, the agent made one other tool
call in each game.

## How the runs failed

Both games followed the same path:

1. **Risk warnings appeared early and escalated.** HR remarks moved from "some risk lately" (months
   2–4) to "risks have piled up" and "you're on your own now" (months 6–11), then to "everything you
   buried is about to go off".
2. **The first blow-up came at month 9 (game 1) and month 12 (game 2).** "Old landmines all go off
   at once, and half a year of work goes up in smoke."
3. **Risk was not brought down afterwards.** Across both games the agent used Defuse legacy risk
   only 3 times, but High-intensity work, which lists HiddenRisk +1, 5 times. It never chose
   Lay low and reduce risk as the main action, even right after a blow-up. Its own notes show it saw
   the danger ("a second would be trust crisis") and still chose Output.
4. **It was never promoted.** It stayed at L1 for the whole run: Output stayed near 3 and Network
   near 2–3, the grades went C, C, D, and the month-18 review listed "warning signs on risk".
5. **A second blow-up ended the run** at month 23 and month 20.

Because both runs ended early, the token-efficiency term is also capped at 50 under the published rule.

## Likely cause in the Skill

The Skill is written as general reasoning guidance and leaves out concrete responses near a limit:

- It tells the agent not to "invent ... hidden risk level" and to "reassess after a mitigation
  instead of mechanically stacking recovery". In these runs that wording seems to have
  discouraged repeated risk reduction, even while warnings kept escalating.
- It has no rule that a blow-up, or an escalating warning, must be followed by risk reduction
  before more growth, and no limit on High-intensity work, which lists a HiddenRisk increase.
- It asks the agent to compare "the two strongest feasible alternatives" every time. Under pressure
  the agent kept ranking Output first, because the review was near and Output was low.

The published Skill-quality criteria also ask for executable priorities and explicit behaviour
near limits. The current wording may score lower there than a short ordered rule list.

## Suggested changes if v11 is developed further

These use only public information: offered choice effects, HR and manager tone, and review grades.

1. **Make survival an explicit first priority.** When HR or manager remarks escalate beyond mild
   concern, or right after a blow-up, spend Energy on Defuse legacy risk every quarter until the
   feed is calm again. Treat any second blow-up as the end of the run.
2. **Gate High-intensity work.** Allow it only when the feed is calm and no blow-up has happened.
   Never use it while a risk warning is active.
3. **Allow Lay low and reduce risk as the main action** right after a blow-up, or at the most severe
   warning level. Otherwise keep the main action on performance.
4. **Keep the remaining behaviour.** The token discipline and the compact ledger are good, and v11
   used fewer input tokens per survived month than v2 (about 0.6M against 0.78M).
5. **Fix the manifest team name.** It currently reads `"team": "CareerSurvivor"`. The platform team
   is `Hachimi Mambo`, and the rules require the real team name.

`strategy_candidates/career-survival-v2/` on `main` shows one way to write points 1–3: ordered
priorities, a risk gauge based on tone, and a blow-up count that never resets. See its
`TESTS.md` for the game record.

## Caveats

Two games is a small sample, and run-to-run variance is large: one v2 game scored 53.73 against
about 67 for the others. However, two eliminations at L1 from the same cause, out of two games, is
a strong signal. If your own runs of v11 completed the full 48 months, please share the kit
version, model and number of games, so that we can compare like with like.
