# bianshang2026: candidates

Owner: bianshang2026. Inactive strategy versions, kept for reference.

| Folder | What it is |
|---|---|
| `collaborator-main-bba3f12b-before-v11/` | The four-Skill solution as it stood on `main` at bba3f12, before v11 replaced it |
| `review-cycle-v10/` | v10, review-cycle planning |
| `project-v8-bcf17d6c-failed/` | v8, marked failed (candidate for deletion once confirmed) |

Kept in their original place, because the runtime and tests under `techarena-career-sim/` load files
from them by path:

- `techarena-career-sim/solution/`: the active working copy (CareerSurvivor v11), used by `make play`,
  the dashboard and the tests.
- `techarena-career-sim/strategy_candidates/legacy-v9.1-before-score-standard-20261026/`: used by
  `career_sim_runner/guard_config.py`, `decision_review.py` and four tests.
- `techarena-career-sim/strategy_candidates/fusion-v6-86ea2795/`: used by two tests.

The development history is in `techarena-career-sim/docs/IMPROVEMENT_LOG.md` and `TEST_HISTORY.md`.


## 2026-10-30 local archive

[All available local versions through v31](archive-2026-10-30-v31/README.md), with validation limits.
[Cleaned local run data and reports](../../data/bianshang2026/archive-2026-10-30-v31/README.md).
