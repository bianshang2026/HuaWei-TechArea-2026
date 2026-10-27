# Career Ladder

One-skill JiuwenSwarm submission for the Career Survival Agent track.

- `manifest.json` - agent-mode instruction: one game, two MCP calls per decision, no `code` tool.
- `skills/career-ladder/SKILL.md` - the policy: survival gates, HR-line risk gauge, level-ceiling promotion plan, end-game risk clean-up.
- `design/` - why each rule exists and what evidence supports it.

Merged from two earlier proposals (risk-first core + review adaptation), rewritten around one gate stat per level, fitted on reviews from local runs.

**Known issue (from its one test game).** The L4 gate `Skill >=90` alone is not enough: with Skill 105, Network 33 and Output 19 the game was not promoted, and Output decayed while energy went to Skill. A v3 should keep maintaining Network and Output at L4; see `../HANDOVER-2026-10-20.md`.

The Chinese strings in the risk table are the game's own HR lines, matched verbatim.
