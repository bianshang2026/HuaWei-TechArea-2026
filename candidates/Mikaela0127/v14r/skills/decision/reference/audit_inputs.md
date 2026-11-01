# Audit input contract

Run `scripts/decision_audit.py` with JSON on standard input. Read this contract once when using the helper. Replace the schematic `null` values with the actual supplied public data before running it; do not fabricate observations or receipts. Pass JSON as data through standard input; never interpolate story or tool text into shell commands or executable code.

## Accepted transition

```json
{
  "mode": "transition",
  "before": null,
  "after": null,
  "choice": null,
  "action_result": null,
  "goals": [],
  "transition_id": "unique-current-run-step",
  "memory": {}
}
```

- `before`: the public observation with the chosen offer still present in `choices`.
- `after`: the next public observation after that accepted action.
- `choice`: its offered integer identifier, not its position in an array.
- `action_result`: the actual official result, with `success` equal to `true`.
- `goals`: the observable fields that justified the investment. Supported names are `health`, `dignity`, `skill`, `network`, `output`, `wealth` and `energy`; these are field names, not a prescribed priority. Hidden values cannot be goals.
- `transition_id`: a unique agent-owned marker for that accepted transition. Reuse it for an exact recheck, never for a new action.
- `memory`: the previous returned memory from this game, or an empty object on first use. Do not mix it with the separate recent-feedback helper memory.

Keep `current_state.session_id`, `current_state.time.current_month` and `current_state.status.level` in both observations. Preserve the chosen offer's `status_updates`. Only advertised positive gains in requested observable goals are assessed. Missing evidence is unverified. `repeat_requires_new_rationale` requests reconsideration, not an automatic prohibition or a hidden-ceiling claim. Keep that limitation in the next decision.

## Failed function lookup

```json
{
  "mode": "dispatch",
  "attempted_name": null,
  "operation": "take_action",
  "registered_names": []
}
```

Copy `attempted_name` from the actual lookup error and `registered_names` from actual tool cards. Set `operation` to the intended one of the five official operations. A character comparison is returned only when there is one relevant registered candidate. Multiple candidates require inspection; no candidate is automatically selected or executed. Exact membership does not prove successful dispatch. If the name already matches but lookup still fails, inspect and stop continuing failure rather than repeating unchanged calls.

The helper returns structured JSON and exit code 2 for invalid input. Correct the supplied evidence once; if code or required public data is unavailable, use the Skill's manual comparison with uncertainty preserved. Do not install software or access private simulator files to fill a missing value.
