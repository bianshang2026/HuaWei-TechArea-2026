# Local test record

`README.md`, `manifest.json`, `design/` and `skills/` here are identical to the `solution/` folder
of the ZIP prepared for the 27 October score release. That ZIP also contains `presentation.mp4`,
which is not committed. Two files here are not part of the ZIP: this record, and
`video/slides.json`, the narration script for the video (one entry per slide, answering the five
required questions in order).

Local games on engine 1.0.6 / data 1.0.8, model DeepSeek V4.1 Flash through the team's own key
(the official evaluation uses deepseek-v4-flash, so results may differ). Games 1 and 2 ran before two
review edits to the Skill: the rule-conflict clause now names its exceptions, and the reason
given for using surplus wellbeing was corrected. Both games already included the rule changes
described in `design/decision_report.md`. Games 3 and 4 used the exact ZIP contents.

| Game | Outcome | Score | Level | Review grades | Input tokens |
|---|---|---|---|---|---|
| 1 | completed, 48 months | 67.87 | L5 | C, B, B, B, B, A, B, B | 37.9M |
| 2 | completed, 48 months | 68.41 | L5 | C, B, B, B, B, A, B, B | 37.7M |
| 3 | completed, 48 months | 53.73 | L4 | C, C, C, B, B, B, B, B | 37.3M |
| 4 | completed, 48 months | 66.91 | L5 | C, C, B, B, B, A, A, A | 37.4M |

Mean 64.23, no eliminations. Game 3 shows the variance between runs: it received three C grades in
the first eighteen months and finished at L4.

Two variants were tried and rejected on the same setup, two games each:

- Energy only on statistics that still rise, Skill learning by default, no high-intensity work after
  month 36: 65.34 and 55.48.
- The same plus restoring any statistic below its best at the current level before each review:
  61.99 and 65.55.

In these runs the slowest step was L4 to L5, which came only after Skill had risen far above its
level at the previous promotion, while changing Energy allocation moved scores little.
