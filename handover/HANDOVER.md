# Handover: local evaluation results and next runs (2026-10-20)

All results are local runs on the official kit (`RAI-Internal/techarena-career-sim` @ 042e5a0), engine 1.0.5, model DeepSeek V4.1 Flash. One full game takes about 14 minutes and costs about CNY 1.0-1.3 in API fees.

## 1. Environment notes

- The official docs state that the cloud evaluation uses `deepseek-v4.1-flash`. On DeepSeek's own API the model id is `deepseek-flash` (its `/models` endpoint names it "DeepSeek-V4.1-Flash"); `deepseek-v4.1-flash` returns HTTP 400 there. Set `MODEL_NAME="deepseek-flash"` in `.env` when using the DeepSeek API directly.
- `make play` upgrades the engine to 1.0.5, but the next `uv run` re-syncs to 1.0.2 from `uv.lock` (1.0.2 is delisted on PyPI). Install 1.0.5 into `.venv` once, then always run with `UV_NO_SYNC=1`:
  `UV_NO_SYNC=1 uv run python -m career_sim_runner play --submission <solution-dir>`
- `tools/run_games.sh` plays several games in a row and appends one row per game to `results.tsv`.
- There is no seed hook: each game draws random events from a fresh session id. **One game per version is not enough to compare versions.** The same solution scored 28.3 and 64.3 in two games.

## 2. Ending-score formula (fitted exactly on 24 public data points)

`3*Level + 20*min(Wealth/80,1) + 0.75*(Health+Dignity) + 15*min(Skill/120,1) + (10 - Risk) + 10*min(Network/60,1)`

Risk is the risk_control raw value, where 0 is best. `competition_partial_score` = 0.7 x this. Where the points are lost:

- Each level is worth 3 points, and salary rises steeply with level (L4 0.7, L5 1.0, L6 1.5, L7 2.3 per month). So promotion speed drives both the level and the wealth terms.
- Skill above 120 and Network above 60 earn nothing.
- Leftover hidden risk at the end costs up to 10 points.

## 3. Mechanics observed (patterns in our logs, not official rules)

Everything in this section is an observation or hypothesis from at most eight local games. Treat it as a starting point to test, not as a rule.

- **Review timing:** the six-month review settles on *entry* to months 6, 12, 18, and so on, and uses the state at the end of the previous month. The quarter that counts is therefore months 3, 9, 15, ..., plus the stories in the two months after it.
- **Candidate promotion predictors** (state before the review). These fit every review we observed, but the sample is small:

  | Level | Predictor |
  |---|---|
  | L1 | Network >=3 and Output >=3 |
  | L2 | Network >=6 |
  | L3 | Output >=16 |
  | L4 | Skill >=90 **and** Network ~35+ **and** Output ~23+ |
  | L5 | Skill ~130 |

  Some C reviews were promoted, so the grade alone does not appear to decide. The L4 row needs all three: one game with Skill 105, Network 33 and Output 19 was not promoted.
- **Output appears to decay** unless it is maintained. In one game, Output fell from 20 to 12 at L4 in six months when energy went elsewhere. In the other games, buying `Prepare report materials` every quarter kept Output at its plateau.
- **Plateaus:** the displayed stats stopped rising at the same values across games: L1 9/3/3 (Skill/Network/Output), and at L4 Network 36 / Output 26. Whether progress continues below the display is unknown.
- **Skill at L4** came mostly from story choices, not quarterly actions: in game 1, 55 of the 60 Skill points gained at L4 came from stories (automation, training others, publishing methods, learning new technology). `Skill learning` gave +1 for 2 energy.
- **Hidden risk:** two blow-ups eliminate the run. The HR small-talk line in the monthly feed appears to work as a gauge. The game prints these lines in Chinese, so the skills match the literal text:
  - `干得还不错` ("doing well, keep it up") = calm
  - `有点风险` ("some risk, not a big problem yet") = some
  - `积攒了不少风险` ("you have built up a lot of risk") = high
  - `自求多福` ("you are on your own") / `雷全要炸` ("the old landmines are about to blow") = critical

  `Defuse legacy risk` and `Lay low` lower the risk by 1 each. Story choices that preceded risk jumps: reviewing only part of a change, shipping a shortcut hotfix, accepting a later fix for a security hole.
- **Broke:** at L1, if a game misses the month-6 promotion, the low salary, the C-review penalty and small story costs can keep wealth near 0 until elimination at month 12.

## 4. Results

| Solution (folder in `solutions/`) | Games | Scores | Notes |
|---|---|---|---|
| Teammate baseline (repo `solution/`) | 2 on 1.0.5 | 60.10, 16.12 | 61M input tokens per full game; earlier versions scored 70.16 and 26.89 |
| `A-risk-first` | 2 | **72.46 (L6), 69.34 (L5)** | best so far; 38M tokens per game |
| B (minimal; not included) | 2 | 28.3 (broke m12), 64.3 | too conservative early |
| C (review loop; not included) | 2 | 65.74, 67.88 | ended once with risk 5 (-5 points) |
| `merged-v1` | 1 | 64.86 (L5) | detonation at m18; ended with risk 5; its "all three at the ceiling" promotion rule was later refuted |
| `merged-v2` | 1 | 63.53 (L4) | risk 0, but let Output decay, so L4 stalled |

Per-game analysis: `analysis/REPORT.md` (42 reviews and the scripts that produced them). The scripts read the raw event logs from `analysis/runs/`, which are not included here (about 10 MB); ask for them if you want to re-run the analysis. Per-month timelines of any game: `python3 tools/timeline.py <output_dir>/events-*.jsonl`. Quarterly choices: `python3 tools/quarterly.py <events>`.

Design docs inside `solutions/` link to `_reference/` files (official docs, an early game replay) that are not included; the official docs are in the public kit under `docs/`.

## 5. Suggested next steps

1. **Write v3 on top of `A-risk-first`.** Keep its balanced quarterly maintenance and add only the changes with evidence behind them:
   - prepare in months 3, 9, 15, ... for the next review;
   - at L4/L5, pick technical story options;
   - in the quarters of months 45 and 48, always use `Defuse legacy risk` + `Lay low` (merged-v2 ended with risk 0 this way).
2. **Compare v3 against A with at least 3 games each**, about CNY 7.5 in total. Report the mean and the spread, not single games.
3. Before every promotion window, check with `tools/timeline.py` whether the candidate predictor in section 3 was met. A missed review can delay promotion by six months.
