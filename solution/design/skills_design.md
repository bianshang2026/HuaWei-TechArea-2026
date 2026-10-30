# Skill design and scoring alignment

## Objective

The automated version score published on 26 October 2026 is:

`0.80 * mean(three quantitative scores) + 0.10 * mean(Skill instruction quality) + 0.10 * mean(three token-efficiency scores)`.

The live-play term uses `quantitative_score`, not `competition_partial_score`. Each weight applies once. For advancing top-ten teams, the final competition score combines 70% Stage 1 and 30% expert review. Documents under `design/` support that expert review; they are not the automated Skill-quality term. No expert sub-weights are assumed.

Our primary decision objective is a strong complete career across varied runs. Early defensible progression and income have a long remaining horizon, but losing employment, financial stability or wellbeing can destroy that benefit. Capability, delivery and relationships develop together; none has an assumed private promotion threshold. Exact dimension weights and failure formulas are not reconstructed from old runs.

## Architecture

There is one `decision` Skill and one JiuwenSwarm agent. Its description identifies the full-run use case, and the manifest loads it once. It contains the operational loop, priority comparisons, review correction, failure recovery and memory discipline in one place. This avoids redundant or conflicting Skill instructions and extra reviewer-model calls. One Skill is a design choice, not a claim that fewer Skills automatically earn a better quality score.

All simulation access uses the original five official MCP tools. The policy needs no `decision_support`, additional status tool, interceptor or hidden memory service. Read-only observation follows each accepted action. An uncertain dispatch is investigated before retry, and explicit official endings stop play. We do not change the simulator, data, public results or model configuration.

An optional standard-library helper compares two supplied public observations. It accepts JSON through standard input and emits JSON through standard output, without file, network or simulator access. It reports net changes, role/month changes and unverified causality. The agent can omit it when Python is unavailable or direct comparison is sufficient. It cannot issue an action, validate a hidden promotion criterion or enforce model compliance.

## Published scoring criteria and design choices

| Component | Design response | Evidence and limits |
| --- | --- | --- |
| Live play, 80% | Protect survival and solvency; compare productive progression, future income and balanced development; correct after feedback. | New-version live outcomes require three authorised runs of the same design and environment. No new result is claimed. |
| Skill quality, 10% | Discoverable front matter, actionable priorities, uncertainty handling, horizon-aware decisions and wording-independent guidance. | Structure checks are necessary; the organiser determines the actual quality score. No local self-awarded score. |
| Token efficiency, 10% | Load once, concise notes, bounded working memory, selective helper/log use and one verified action loop. | Report total tokens per survived month. Cached input remains counted; provider bills are separate. |
| Expert review, top ten | Explain decisions, debugging evidence, code boundaries, generality and limitations consistently across Skill, documents and the required video. | No expert score or eligibility is assumed. The video remains to be produced. |

Efficiency is 100 at up to 500,000 tokens/month, zero at 3,000,000 or more, and linear between. A run ending before month 48 is capped at 50; missing token/month evidence earns zero under the published calculation. Wall-clock time is not scored. These public thresholds guide overhead reduction, not in-game risk or promotion decisions. A five-point live-play improvement contributes four automated points; a ten-point efficiency improvement contributes one. These comparisons do not justify neglecting survival or the other components.

## Generality and evaluation

Decisions depend on offered actions, public costs, current-run warnings, actual changes and review feedback. The policy has no named-event answer map, fixed role ceiling, unpublished safety band or promised promotion route. Changed events, ordering and parameter values should therefore trigger reassessment rather than a remembered answer. Whether the model consistently follows this policy remains an empirical question.

Validate format, helper isolation, score boundary cases, missing data and version matching without model calls. Retain original run evidence and version fingerprints. Include every authorised evaluation, including early elimination; do not cherry-pick strong runs or combine versions. Local estimates remain labelled as development references. Structural validation does not check all semantics or establish submission compliance.

Official source: https://techarena-career-sim.readthedocs.io/en/latest/competition-rules.html

## Current delivery status

This revision replaces the active policy and English design documents; earlier controllers and evidence are preserved in a local archive outside this submission. It has no newly measured game outcome or billed-token improvement. A genuine English `presentation.mp4` is still absent, so the final package is not ready for official submission.
