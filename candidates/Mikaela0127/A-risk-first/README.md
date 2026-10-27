# Risk-First Career Survival

Single-agent JiuwenSwarm skill bundle for the 48-month Career Survival Agent simulation.

The runner injects `manifest.json`'s instruction and installs `skills/risk-first-play/SKILL.md`. Load that skill once, call `show_employee_handbook()` once, create one game, and follow the observation/action loop until an explicit ending. The skill uses the offered choice numbers and `status_updates`; it requires no helper script or extra code calls.

Design rationale and evidence are in `design/skills_design.md` and `design/decision_report.md`. It was designed from the public documents and one game replay. It was then played twice locally: 72.46 (L6) and 69.34 (L5); see `../HANDOVER-2026-10-20.md`. The baseline scores cited in `design/` come from earlier baseline versions.

The Chinese strings in the skill are the game's own HR lines, matched verbatim.
