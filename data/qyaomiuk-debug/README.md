# qyaomiuk-debug: game data

Games run on qyaomiuk-debug's machine. Add them from the repository root with `data/ingest.py`
(see `data/README.md`); it creates `data/qyaomiuk-debug/<date>-<version>/<run id>/` and adds one row per game to
`data/games.csv`. Record the kit commit, engine and dataset versions, and the model, so the games can
be compared with everyone else's.
