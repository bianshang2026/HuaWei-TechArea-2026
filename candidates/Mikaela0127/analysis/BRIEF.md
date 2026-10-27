# Brief: find the promotion rule in Career Survival Agent logs

Work only inside this folder. Do not read anything outside it, do not open any `.env` or credential file, no network.

## Data

`runs/gN-X.events.jsonl` - full tool-event logs of 6 games of a 48-month workplace simulation (engine 1.0.5), played by an LLM agent through MCP tools. `observe` results (tool_name ending in `observe`, JSON in `payload.delta.raw_output.result`) contain `current_state.time.current_month`, `current_state.status` (health, dignity, skill, network, output, wealth, level, energy, duration_in_level), `choices` (quarterly actions carry `energy_cost` and `status_updates`), and `events` (monthly feed text: salary, HR small talk, review grade "Half-year performance bonus (X)", "Promotion notice ..."). `take_action` calls carry the chosen integer. `runs/gN-X.score.json` - ending score. Games 2 (eliminated month 12) and 1,3,4,5,6 (full 48 months).

Helpers: `timeline.py <events>` prints one line per month (level, stats, HR risk tier, review grade, PROMO). `quarterly.py <events> [max_month]` lists quarterly actions chosen. Feel free to write your own scripts here.

## Current hypothesis (try hard to refute it)

H1. Displayed Skill/Network/Output stop rising at per-level ceilings (L1 9/3/3, L2 ~21/7/6, L3 ~42/21/16, L4 Network 36 / Output 26, Skill uncapped at L4).
H2. Promotion happens at the first 6-month review after all three reach the ceiling; at L4 the gate is Skill around 90 (no promotion at 84-86, promotion at 94-107). Review grade alone does not decide.

## Questions

1. Per game and level: max displayed Skill/Network/Output and the months they stayed flat. Are these hard ceilings, or diminishing returns? Same values across games?
2. For every review month (6, 12, ..., 48): stats in the month before, grade, promoted or not. Find the simplest rule (thresholds or weighted sum per level) consistent with ALL data points; list any that contradict H1/H2.
3. L1->L2 at month 6: games 1,4,5,6 were promoted, 2 and 3 were not, with identical displayed stats at month 5 (9/3/3). What differs (quarterly actions in months 3 and 6, story choices, HR risk tier, wealth, anything else)?
4. Where does growth come from? Compare the visible stat change across a quarterly action with its displayed `status_updates`, per level. Which actions/story choices produce the large Skill gains seen at L4 (about +3/month)?
5. Wealth: which story choices cost or gave wealth? What drove game 2 to "Broke"?
6. Hidden risk: which choices preceded HR tier rises and the detonation in game 6 (around month 41)?

## Deliverable

`REPORT.md` (max 1200 words, English): a short answer per question with a supporting table, each claim marked EVIDENCE (with game/month) or HYPOTHESIS, and concrete policy recommendations for an agent that wants the earliest promotions. Keep scripts you used in this folder. Final message: at most 150 words.
