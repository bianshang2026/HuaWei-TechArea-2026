# Game data

Results of local games, so that versions can be compared on the same terms. `games.csv` has one row
per game; the folders hold the cleaned score report of each game and, for selected games, the
compressed event log.

```
data/
  games.csv                       one row per game, for the whole team
  ingest.py                       adds games: cleans local paths, writes the files below, updates games.csv
  <owner>/<date>-<version>/<run id>/
      score_report.json           the runner's report, local paths replaced
      events.jsonl.gz             optional: full event log, compressed, local paths replaced
```

`<owner>` is the GitHub name of the person who ran the game, not the author of the version.

## games.csv columns

| Column | Meaning |
|---|---|
| `owner`, `version`, `run_id`, `date` | Who ran it, which version (folder name in `official/` or `candidates/`, or a label with the commit), the output folder name, and the date |
| `kit`, `engine`, `data` | Official kit commit and simulator engine and dataset versions. Compare scores only within the same engine and dataset |
| `model` | Model and where the key came from. The official evaluation uses the organisers' key through OpenRouter |
| `outcome`, `months`, `score`, `level` | Ending outcome, months survived, `quantitative_score`, final level |
| `grades` | Half-year review grades, in order |
| `input_tokens`, `output_tokens` | Token usage for the game |
| `events` | Whether the compressed event log is stored |
| `note` | Anything that affects comparison, for example a wording change since the game was played |

## Adding games

From the repository root, once per batch of games of one version:

```sh
python3 data/ingest.py --owner <GitHub name> --version <label> --kit <kit commit> \
    --engine <engine> --data <dataset> --model "<model (key source)>" [--events] [--note "..."] \
    <path to .career_sim_runner/<instance>/outputs/<team>/<run id>> ...
```

- Store `--events` only for games worth reading later, such as eliminations or the best and worst
  of a version. An event log is roughly 0.5–2 MB raw and 40–140 KB compressed.
- The script refuses to write a file that still contains a home directory, temporary folder or drive
  path (plain, JSON-escaped, network or `~/`), or the local account name (for example inside a directory listing the agent printed). Still
  check the diff before committing.
- Never add `.env`, API keys, transcripts with secrets, or videos.
- Event logs contain the game's story text. Use them for analysis only; copying event wording or
  answers into a Skill is prohibited by the competition rules.

## Current contents

The initial 23-game import was run on Mikaela0127's machine with DeepSeek V4.1 Flash through the team's
own key: nine on 20 October (engine 1.0.5) and fourteen on 27 October (engine 1.0.6, dataset 1.0.8).


### 2026-10-30: bianshang2026 archive

Added 33 local session summaries, preserving all 35 saved run segments and the public manual logs in [the owner archive](bianshang2026/archive-2026-10-30-v31/README.md). The previous 23 rows are preserved. Interrupted observations and unknown fields remain distinct from terminal scores.
