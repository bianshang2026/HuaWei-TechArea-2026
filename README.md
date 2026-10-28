# Hachimi Mambo: Huawei Tech Arena UK 2026

Team repository for the Career Survival Agent challenge. Private; do not commit API keys, `.env`
files, raw game outputs or videos.

## Layout

| Path | What it holds | Owner |
|---|---|---|
| `official/` | The version actually submitted: `solution/` (byte-identical to the uploaded ZIP, minus the video), `TESTS.md`, `SUBMISSIONS.md` (each upload that counts, with its submission ID and checksum), and `video/` (script and slides) | team |
| `candidates/bianshang2026/` | bianshang2026's inactive versions | bianshang2026 |
| `candidates/Mikaela0127/` | Mikaela0127's other versions, log analysis and tools (game runner, video builder) | Mikaela0127 |
| `candidates/qyaomiuk-debug/` | qyaomiuk-debug's versions | qyaomiuk-debug |
| `data/` | Local game results, one folder per member who ran them: `games.csv` (one row per game) and cleaned score reports, plus selected event logs. Add games with `data/ingest.py` | team |
| `techarena-career-sim/` | Local runtime based on the official kit, with bianshang2026's additions. `solution/` inside it is that runtime's working copy, not the submitted version | bianshang2026 |

## Conventions

- `official/` changes only when a new version is uploaded. Record each upload in
  `official/SUBMISSIONS.md`, and keep `official/solution/` identical to the ZIP that was sent.
- Each version folder uses the official layout (`manifest.json`, `README.md`, `design/`,
  `skills/<name>/SKILL.md`). New versions add a `TESTS.md`: kit and engine version, model, number of
  games, and scores. Older folders may lack one. A version without played games is not a candidate
  for submission.
- Everything inside a submitted `solution/` must be in English.

## References

- Official rules and submission format: <https://techarena-career-sim.readthedocs.io/en/latest/>
  (read `competition-rules`, `submission` and `api-key`).
- Competition site: <https://techarena-uk.hydro.ac/>
