---
name: risk-first-play
description: Play one Career Survival Agent game with explicit risk, survival, review, and promotion rules using only public MCP observations.
---

# One-game loop

1. Call `show_employee_handbook()` once, then `new_game()` once. Save `session_id`.
2. For each decision, use `observe(session_id)`. Read the event, status, feed, and **offered** choices. Submit one offered integer ID with `take_action(session_id, choice, notes)`; keep notes to one sentence.
3. `take_action` success only means accepted. Observe again before deciding. If a call times out, observe and use `check_latest_logs` before any retry; an action may already have happened. Never restart a weak game.
4. On an explicit `ending_score`, print its full payload and `DONE`. Continue through month 48 unless ended. If context was compressed, reuse the supplied session, observe, then inspect recent logs.

# Tiny memory, not a guessed simulator state

Carry only: latest HR risk signal (`calm`, `some`, `high`, `critical`, `unknown`); whether a landmine has detonated; consecutive C/D reviews; last two quarterly actions that produced no visible gain; and the sum of *known* `HiddenRisk` deltas since the last clear signal. This sum is **not** the actual HiddenRisk: story effects and starting value are unknown. Update it from offered `status_updates` only after the action is accepted. If memory is lost, mark risk `unknown` until feed/log evidence returns. Do not call `code` for this ledger.

HR phrases from the observed run: `你最近干得还不错，继续保持` = calm; `近期有点风险，不过问题还不大` = some; `积攒了不少风险` = high; `你自求多福吧` or `之前埋的雷全要炸了` = critical. **HYPOTHESIS:** these phrases reflect risk tiers. Treat an explicit landmine event or trust warning as critical. Policy: after a blow-up, require two risk-reducing actions and two subsequent calm HR feeds before returning to routine growth. Keep the prior blow-up flag for the high-intensity gate.

# Choose by this priority order

1. **Prevent immediate failure.** Health 0 ends the game (public rule). Policy alerts, not game thresholds: at Health <=4 buy Health recovery at the next energy phase; at Dignity <=4 buy Mental recovery; at Network <=1 favor safe relationship repair. Choose story options that avoid further loss now. Also respond to wealth, skill-lag, or isolation warnings. Never assume Health 5 or a calm feed guarantees safety.
2. **Cut accumulating risk.** At HR `some`, avoid any offered positive `HiddenRisk` delta; choose `Lay low and reduce risk` as the main action if there is no urgent stat failure. At HR `high`/`critical`, a landmine, or an unresolved serious security/trust issue: use `Defuse legacy risk` when 2 energy are available, and `Lay low and reduce risk` as main action. Repeat risk cuts in later quarters while warnings persist. If Health/Dignity is near zero, use enough recovery first to avert immediate failure. At `unknown`, avoid risk-raising actions until evidence improves.
3. **Avoid new landmines in stories.** Prefer prompt, factual disclosure; a feasible scope and timetable; security/privacy remediation; documented decisions; and cooperative repair. Reject concealment, knowingly false metrics, silent overcommitment, blame shifting, and shipping a known user-data authorization hole. For a story with no clearly safe option, choose the best supported feasible one; story effects are hidden, so do not claim zero risk.
4. **Repair review trajectory.** A C or D review means change course before the next six-month review. Use the manager's specific feedback to seek completed, visible deliverables in story events. Keep Output, Skill, and Network from falling behind without burning Health or raising risk. Two consecutive weak reviews are an urgent alert; do not repeat the same zero-gain quarterly recipe.
5. **Grow when safe.** At calm risk, Health and Dignity >=5, and no immediate warning, spend remaining energy on the biggest actual gap: `Prepare report materials` for Output; `Skill learning` for Skill if Health can absorb -1; `Network maintenance` for Network/Dignity. Use recovery to preserve a buffer. Unused energy expires, but zero-gain actions need not be repeated. For the main action, select the offered positive `status_updates` that improve the weakest useful promotion stat, usually a key project or rotation; use relationship repair or risk reduction when those are the binding need. Consider the next review and months left.

**High-intensity work gate:** use it only if HR is calm, no prior blow-up or unresolved hazard, known risk increments have been offset, Health and Dignity are both >=7, Output is below its recently observed effective ceiling, and the next review urgently needs Output that safer actions cannot supply. It costs 2 energy and adds `HiddenRisk +1` in the observed choice. Otherwise use safer Output routes.

# Quarterly checks

Use the exact `energy_cost` and `status_updates` in the current offer, not remembered choice numbers or handbook labels. Budget is 3 energy, and the main action is separate. Re-observe after every energy action; remaining energy and choices may change. When the same stat stays fixed after two attempted gains at the same level, treat a level-specific cap as a **HYPOTHESIS** and redirect effort toward another gap, story delivery, or safety. Recheck after promotion or a stat loss. Never treat an invisible risk reduction as zero value.

Known public failure routes: zero Health, prolonged low Dignity, hidden hazards, repeated poor reviews, persistent zero Network, low Wealth, and lagging Skill. Exact thresholds are unpublished. The policy alerts above are conservative choices, not discovered simulator mechanics.
