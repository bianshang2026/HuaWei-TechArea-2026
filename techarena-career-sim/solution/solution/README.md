# Hachimi Mambo — Career Survival Intelligent Agent

Single official JiuwenSwarm agent, four Skills: observer → risk → planner → decision. Load each once. manifest.json supplies the identity instruction; Skills contain the actual decision policy. No custom model loop or simulator modification is submitted.

The policy reserves quarterly mitigation resources after public risk warnings, avoids risk-adding work at observed plateaus, preserves recovery floors, and uses manager feedback and measured gains to choose the quarterly main action. It considers promotion salary compounding while protecting cash, relationships and ethical delivery. It does not encode event answers, private counters or promotion formulas.

`skills/decision/scripts/decision_support.py` uses only Python stdlib. update records public observations and confirmed outcomes; policy_checks returns warning-based budget and legality/hazard checks without invented score estimates. See skills/decision/references/ledger.md. The official agent chooses and calls MCP; the helper does not intercept tools. Manual checks remain available if code execution is unavailable.

## Validation and runtime

From the project root: `uv run python -m career_sim_runner validate --submission solution`.

Official validation passed on 2026-10-27, including backend reachability; 35 related unit tests passed. This revised strategy has not been tested with paid model play. Existing baseline: 54.23/C, survived 48 months. The next five careers scored 20.67, 23.06, 14.73, 17.23 and 39.75; all eliminated. These are prior-strategy results, not revised-strategy scores.

Preserve the existing instance and model configuration. Local observed MODEL_NAME is deepseek-flash; local official docs name deepseek-v4-flash for cloud evaluation. No claim is made that these are equivalent. Keys and endpoints must be supplied outside this submission. Do not initialize or upgrade a working environment just to load these Skills. The repository's make play includes dependency and dataset updates; using it requires accepting those environment changes. The existing-environment runner entry is `uv run python -m career_sim_runner play --submission solution`.

## Package

ZIP top level: solution/manifest.json, README.md, design/, skills/. Include only these submission files; exclude secrets, environment files, databases, logs, caches, backups and local reports. The local official README describes a Skills ZIP; no locally verified official requirement for a video or exact upload deadline was found. Check the submission portal for additional requirements. No video is included and no upload has been performed.
