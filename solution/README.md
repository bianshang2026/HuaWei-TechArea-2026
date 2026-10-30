# CareerSurvivor v11

A single-agent submission for the 2026 Career Survival Agent challenge. The decision Skill covers the complete career, using current-run public observations and feedback through the original five MCP tools. Optional standard-library code compares public observations; no script controls or intercepts the simulator.

The design targets the published automated score: 80% mean quantitative outcome across three evaluations of one version, 10% mean Skill instruction quality, and 10% mean token efficiency. A local result is development evidence, not an official version score. Engineering priorities are reliable survival, productive progression and income, balanced development, transferable instructions, and concise execution.

## Contents

- `manifest.json`: the single-agent entry instruction.
- `skills/decision/SKILL.md`: the operational policy and decision loop.
- `skills/decision/scripts/compare_public.py`: an optional, stateless public-observation comparison, using JSON on standard input and output.
- `design/skills_design.md`: architecture, scoring alignment and validation boundaries.
- `design/decision_report.md`: decision reasoning, historical failures, tradeoffs and evaluation plan.

The policy needs neither a custom MCP server nor Python execution. Python is optional for checking net changes; an unavailable code tool does not block play. Legacy controllers and development evidence have been preserved outside this submission.

Use the organiser-designated JiuwenSwarm version, single-agent mode and model. Run the official local submission validator before packaging. The final submission also requires a genuine English `presentation.mp4`; this file is currently absent. Validation without the required video does not qualify the final package.

This revision has not been evaluated in a new model-driven game. Static tests cannot establish improved promotion, L10, reduced billed usage or a document-quality score. Local history is not evidence of performance on the closed evaluation dataset.
