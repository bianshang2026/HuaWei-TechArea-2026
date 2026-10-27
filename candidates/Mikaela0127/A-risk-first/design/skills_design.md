# Skill design

## Architecture

One `risk-first-play` skill holds the full decision procedure. The manifest tells the agent to load it once. No helper or ledger script is installed: the simulator already supplies energy costs and effect deltas, and retyping observations into Python was a major baseline token cost. The only persistent memory is a short risk/review/plateau tuple. One action is submitted per observation.

## Evidence boundary

Public rules and failure routes come from [`handbook.rst`](../../../_reference/official-docs/handbook.rst), [`rules.rst`](../../../_reference/official-docs/rules.rst), and [`failure-and-ending.rst`](../../../_reference/official-docs/failure-and-ending.rst). The exact `HiddenRisk` action deltas and choice labels are from [`observe-samples.json`](../../../_reference/game1/observe-samples.json). The month-9 detonation, month-13 elimination, HR phrases, and two C reviews are from [`replay-game1.md`](../../../_reference/game1/replay-game1.md). The runner loop and recovery semantics follow [`identity.md`](../../../_reference/runner-prompts/identity.md).

**HYPOTHESIS:** HR small-talk phrases reflect risk tiers. They are treated as warning signals, never as numeric measurements. **HYPOTHESIS:** L1 Skill/Network/Output can plateau near 9/3/3; the skill requires two observed zero-gain attempts in the same level before redirecting. This does not prove a hard cap or say promotion thresholds. HiddenRisk absolute value, reset behavior, and detonation threshold remain unknown. The known-delta sum is never called the true counter.

## Resource efficiency

Normal loop: one `observe`, one `take_action`; the next `observe` is the next decision's observation. No per-turn code call, no copied JSON ledger, and no routine log call. Logs are reserved for continuation, ambiguous action failures, and rare warning diagnosis. The skill itself is short enough to load once and retain as a compact policy.

## Evaluation limits

This bundle was built from the supplied public evidence only. The workspace cannot run the game. Static validation checks format, not survival, model compliance, or score. Testing should record survival month, level, review sequence, HiddenRisk warnings/blow-ups, action deltas, token use, and quantitative ending score across several seeds and model runs.
