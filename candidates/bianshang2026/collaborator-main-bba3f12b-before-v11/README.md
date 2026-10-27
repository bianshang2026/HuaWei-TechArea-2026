# Hachimi Mambo: Career Survival Agent submission

Team: Hachimi Mambo. Submission: Career Survival Intelligent Agent. Runs in the official JiuwenSwarm 0.2.4b3 single-agent mode (`"mode": "agent"`).

## Skills

The manifest instruction chains four Skills inside one agent. They are applied in this order before every action:

| Skill | Role |
|---|---|
| `observer` | Reads public state through `observe`, records exact offered choices, reviews, warnings and the actual outcome of each action. |
| `risk` | Screens every candidate for survival exposure: health, dignity, weak reviews, isolation, finances and public warnings. |
| `planner` | Compares the best two or three legal options over three horizons: the next action, the next review, and the remaining months. |
| `decision` | Selects one offered choice, writes short notes and calls `take_action`. At quarterly commitments and after a weak review it uses the bundled helper `scripts/decision_support.py` (Python standard library only) through the code tool, as described in `skills/decision/references/ledger.md`. |

The helper keeps a session-bound ledger of observed gains, flags weak reviews, and rejects candidates that were not offered, that carry a known elimination consequence, or that repeat a zero-gain action without new evidence. It reads only data returned by the official MCP tools and writes only its own JSON memory file in the agent workspace. It never calls the simulator itself.

## Local checks

From the participation repository root, with the official environment installed:

```sh
python -m pytest -q
python -m career_sim_runner validate --submission solution
python scripts/offline_mcp_smoke.py
```

The offline smoke test drives a real local MCP server with a temporary database and a trivial lowest-cost policy. It checks communication and control flow only; it says nothing about the Skills' score.

A full game needs `API_BASE`, `API_KEY` and `MODEL_NAME` in the repository's `.env` (the competition model is `deepseek-v4-flash`). Keys never go into `solution/` or the submission ZIP. Then run the official setup, start JiuwenSwarm, and play:

```sh
python -m career_sim_runner setup
jiuwenswarm-start --name career_emu
# in another terminal:
python -m career_sim_runner play --submission solution
```

Installing or playing clears the Skills, memory and history of the named JiuwenSwarm instance, so save anything you need first.

The team's local console and JiuwenSwarm use a Python 3.11 virtual environment. A full game from the console first updates the official packages, initialises the distribution data and runs setup; if synchronisation fails it stops before calling the model. Syncing the official environment and loading the current strategy without the API can also be run on their own; loading backs up the instance, runs the official installer and verifies file digests.

## Packaging

The ZIP's top-level directory is `solution/`, containing `manifest.json`, this `README.md`, `presentation.mp4`, `design/skills_design.md`, `design/decision_report.md` and `skills/`. It must not contain `.env`, virtual environments, databases, logs, backups or API keys. Scores are collected at 24:00 UK time on 27 October, 30 October and 1 November 2026; the team's best scored version counts.

## Status

The ledger and quarterly checks in this version passed the local unit tests and the official validator. Their effect on real games, and how often the agent actually calls the helper, still have to be measured in new runs; an old run must not be resumed in place of a fresh comparison.
