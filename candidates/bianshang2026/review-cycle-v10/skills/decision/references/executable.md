# Executable evidence protocol (v9.1)

`scripts/decision_core.py` is standard-library code, actually imported by the local MCP boundary. It computes review context, permitted reasons and quarterly note checks. `scripts/controller.py` adapts that core to public JSON outside this repository. It neither calls a model nor dispatches a simulator action. Do not use the old `decision_support.py` score-range ranking.

When local `observe` already provides `decision_support`, use it directly; the core has already run. Do not add redundant controller calls. Otherwise, if a Python tool is available, run the bundled controller using its actual installed path, with a UTF-8 JSON request on stdin. Resolve paths relative to this Skill; no D: drive path is required. Use `python -X utf8 <actual-skill-path>/scripts/controller.py`. The controller writes exactly one JSON result to stdout; invalid input exits2 and returns an error object without updated state. No third-party packages or API Key are needed.

## Session memory

Keep returned `state` in your own writable workspace, outside this installed Skill. Pass the complete unmodified state on the next request. Persist after each successful controller call using the environment's file tool; do not write public game state to a simulator database. Keep one session per memory. A crash before persisting a transition needs inspection of public observations/logs; never replay the simulator action to rebuild memory.

First request: `{"operation":"observe","observation":<full public observe payload>}`. Later observe requests also include `"state":<previous returned state>`. This records public review/risk feedback and produces `decision_support`; repeated observations do not create duplicate reviews. It does not infer an action from passive changes.

To check candidate proposals, add `"proposals":[{"session_id":"...","choice":<offered integer>,"notes":"..."}]` to an observe request. Quarterly notes follow the four-field contract in SKILL.md. The result reports only covered checks; `passes_covered_checks:true` does not mean optimal or safe in every hidden dimension. Compare useful alternatives yourself. Public costs, goal compatibility and actual history are evidence; no predicted terminal score is manufactured.

After ONE actual `take_action` has returned explicit `success:true`, submit:

```
{
  "operation": "transition",
  "state": <last returned state>,
  "observation": <exact public before observation>,
  "after": <public observe result after the accepted action>,
  "arguments": <actual take_action arguments>,
  "official_result": <actual take_action return object>,
  "sequence": <previous state.actions_accepted plus one>
}
```

Use original public observations and exact tool results, never invented payloads. Observe after an ambiguous response and inspect public logs; do not submit a fabricated successful result. Repeating the last identical transition is idempotent; conflicting, skipped or old sequences fail. Same-time/same-role changes have stronger attribution; cross-month settlement is marked confounded. Role changes invalidate old marginal results.

The script records official success separately from whether notes complied; actual accepted actions must not disappear from memory. `official_action_executed:false` in controller output always refers to the controller itself: it never dispatches anything.

## Deployment limits

Python execution must be available and the agent must actually invoke it. No tool means no executable enforcement; report that limitation and use the text protocol. Packaging this code does not register an MCP server, enforce pre-tool hooks in the official cloud, prove promotion conditions, or guarantee L10. Local proxy checks additionally enforce fresh observations, known plateaus and stop limits. Never edit the official engine or inspect private rules.
