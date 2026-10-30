# bianshang2026: local data archive, 2026-10-30

Cleaned participant-facing data only; the source files stay on the local machine. No simulator database, API credentials, agent private sessions, installed SDK package or video is included.

All available local run segments are retained, including interrupted runs and continuations. `segments.json` carries exact segment metadata and provenance; the team `data/games.csv` has one selected row per simulator session. Continuation usage is not summed across potentially overlapping reports. Unknown environment/model/kit fields remain unknown. Interrupted observations are not terminal scores or completed survival months.

`runs/` includes score/checkpoint/evidence reports, strategy and runner source snapshots and cleaned event/transcript logs. Logs are gzip compressed. `manual/` includes the saved public webpage manual-play logs; they do not contain complete per-action panels, so a later post-incident stat must not be substituted for a promotion-time stat. `reports/` includes local analyses and validation records. Large report JSON files are stored as `.json.gz`; decompress to recover the same cleaned JSON. Historical report links/narrative may refer to original local paths; use `upload-manifest.json` to map the original relative source to the exported file.

Exported local paths/account identifiers and credential strings are removed; source SHA256 and exported SHA256 are recorded separately. Past strategy claims are historical analysis, not verified promotion rules. Event text is for analysis and must not be copied into submitted Skills as memorised answers. Latest v31 has offline checks only; the latest actual Agent run is v30, stopped at month 6 without promotion. v29 reached month 7 in a bounded test and was still L1. Neither interrupted run has a terminal score.

| Run segment | Version | Outcome | Score | Last observed level | Observed month |
|---|---|---|---:|---|---:|
| [20261015T170540Z](runs/2026-10-15-legacy-unknown/20261015T170540Z/) | legacy-unknown | completed | 70.16 | L5 | 49 |
| [20261015T204719Z-c9fca584](runs/2026-10-15-legacy-unknown/20261015T204719Z-c9fca584/) | legacy-unknown | exception:PermissionError |  | L1 | 3 |
| [20261015T205449Z-8f361bb8](runs/2026-10-15-legacy-unknown/20261015T205449Z-8f361bb8/) | legacy-unknown | eliminated | 26.89 | L1 | 24 |
| [20261019T220652Z-14b342be](runs/2026-10-19-legacy-unknown/20261019T220652Z-14b342be/) | legacy-unknown | completed | 60.1 | L4 | 49 |
| [20261020T192048Z-b46ee80b](runs/2026-10-20-v1/20261020T192048Z-b46ee80b/) | v1 | completed | 58.48 | L4 | 49 |
| [20261020T195634Z-28b6be7c](runs/2026-10-20-v2/20261020T195634Z-28b6be7c/) | v2 | completed | 70.67 | L5 | 49 |
| [20261020T215549Z-a0f3f7d8](runs/2026-10-20-v3/20261020T215549Z-a0f3f7d8/) | v3 | completed | 69.78 | L5 | 49 |
| [20261020T222552Z-d742a093](runs/2026-10-20-v4/20261020T222552Z-d742a093/) | v4 | completed | 63.57 | L5 | 49 |
| [20261021T003427Z-761da979](runs/2026-10-21-v5/20261021T003427Z-761da979/) | v5 | eliminated | 35.46 | L4 | 26 |
| [20261021T005952Z-e39d7157](runs/2026-10-21-v6/20261021T005952Z-e39d7157/) | v6 | eliminated | 38.61 | L4 | 41 |
| [20261021T152746Z-24abe4d3](runs/2026-10-21-v7/20261021T152746Z-24abe4d3/) | v7 | completed | 63.27 | L5 | 49 |
| [20261021T172918Z-6f5b1f59](runs/2026-10-21-v8/20261021T172918Z-6f5b1f59/) | v8 | eliminated | 25.73 | L1 | 24 |
| [20261022T142428Z-66ae3f23](runs/2026-10-22-v2/20261022T142428Z-66ae3f23/) | v2 | completed | 64.39 | L5 | 49 |
| [20261022T172309Z-028cb424](runs/2026-10-22-v9.1/20261022T172309Z-028cb424/) | v9.1 | eliminated | 22.37 | L1 | 8 |
| [20261027T210307Z-d83c4319](runs/2026-10-27-v13/20261027T210307Z-d83c4319/) | v13 | execution_guard_tool_name_limit |  | L1 | 3 |
| [20261027T211309Z-recovery-d83c4319](runs/2026-10-27-v13.1/20261027T211309Z-recovery-d83c4319/) | v13.1 | user_stop |  | L2 | 9 |
| [20261027T211800Z-clean-context-d83c4319](runs/2026-10-27-v13.1/20261027T211800Z-clean-context-d83c4319/) | v13.1 | completed | 73.12 | L5 | 49 |
| [20261027T215708Z-7fa5e80b](runs/2026-10-27-v14/20261027T215708Z-7fa5e80b/) | v14 | completed | 73.07 | L5 | 49 |
| [20261027T223500Z-3bd58512](runs/2026-10-27-v15/20261027T223500Z-3bd58512/) | v15 | completed | 54.08 | L4 | 49 |
| [20261027T232648Z-0438e6c3](runs/2026-10-27-v16/20261027T232648Z-0438e6c3/) | v16 | eliminated | 16.98 | L1 | 24 |
| [20261027T235615Z-6b548f5e](runs/2026-10-27-v17/20261027T235615Z-6b548f5e/) | v17 | completed | 60.68 | L5 | 49 |
| [20261028T012958Z-3b21f8d2](runs/2026-10-28-v18/20261028T012958Z-3b21f8d2/) | v18 | continuation_stalled |  | L2 | 21 |
| [20261028T154541Z-1baf78b2](runs/2026-10-28-v19/20261028T154541Z-1baf78b2/) | v19 | eliminated | 24.18 | L3 | 18 |
| [20261028T162752Z-dd5d9a0d](runs/2026-10-28-v19.1/20261028T162752Z-dd5d9a0d/) | v19.1 | completed | 48.33 | L4 | 49 |
| [20261028T175017Z-fff71766](runs/2026-10-28-v20/20261028T175017Z-fff71766/) | v20 | eliminated | 37.5 | L4 | 30 |
| [20261028T184315Z-da64b563](runs/2026-10-28-v21/20261028T184315Z-da64b563/) | v21 | completed | 65.51 | L5 | 49 |
| [20261029T150122Z-df5055f8](runs/2026-10-29-v22/20261029T150122Z-df5055f8/) | v22 | completed | 68.63 | L5 | 49 |
| [20261029T155203Z-f827631a](runs/2026-10-29-v23/20261029T155203Z-f827631a/) | v23 | eliminated | 20.98 | L1 | 24 |
| [20261029T185528Z-c5c73776](runs/2026-10-29-v24/20261029T185528Z-c5c73776/) | v24 | completed | 63.93 | L5 | 49 |
| [20261029T213153Z-6c620541](runs/2026-10-29-v26/20261029T213153Z-6c620541/) | v26 | completed | 60.33 | L5 | 49 |
| [20261029T225406Z-e91e7d4a](runs/2026-10-29-v27/20261029T225406Z-e91e7d4a/) | v27 | user_stop |  | L1 | 12 |
| [20261029T233301Z-0d193766](runs/2026-10-29-v28/20261029T233301Z-0d193766/) | v28 | user_stop |  | L1 | 19 |
| [20261030T023025Z-15655b33](runs/2026-10-30-v29/20261030T023025Z-15655b33/) | v29 | execution_smoke:scope_reached |  | L1 | 7 |
| [20261030T140119Z-41d82845](runs/2026-10-30-v30/20261030T140119Z-41d82845/) | v30 | user_stop |  | L1 | 6 |

## Completeness notes

The transport-disconnected segment at 2026-10-22 month 26 has no score report; its available checkpoint/events/transcript were preserved separately, with no invented score or token count. One historical analysis file had invalid UTF-8 bytes; its exported readable copy substitutes replacement characters and is marked encoding_repaired in the manifest. Original local files are untouched.

| Additional segment | Version | Outcome | Terminal score |
|---|---|---|---|
| [20261022T172655Z-0d4ab228](runs/2026-10-22-v9.1/20261022T172655Z-0d4ab228/) | v9.1 | transport_disconnected | unavailable |

Usage fields are blank when the source only reports zero without available provider usage. Raw reports retain the reported values; zero is not evidence of a free run.
