# Skills design

## Structure

A single skill, loaded once. The flash evaluation model follows short tables and ordered rules more reliably than long prose, and one skill means one `skill_tool` call per game.

## Per-turn tool pattern

`observe` -> `take_action` -> `observe`. No `code` calls and no re-reading of the skill. In local runs this pattern used about 38M input tokens for a full 48-month game, versus about 61M for a three-call pattern that re-typed observations into Python.

## Priority order

1. Survival gates (Health, Dignity, Wealth, second blow-up).
2. Hidden-risk control driven by the HR small-talk line.
3. Promotion: put energy only into stats still below the current level's ceiling.
4. Ending: print the full score.

## Memory

The agent keeps four facts: HR risk tier, months since a blow-up, last review grade, and which stats are capped at this level. Nothing else is tracked, to keep context short.
