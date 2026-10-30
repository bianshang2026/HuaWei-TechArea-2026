"""Read-only development estimates of the published 2026-10-26 scoring formula."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import json
import math
from statistics import mean

SOURCE = 'https://techarena-career-sim.readthedocs.io/en/latest/competition-rules.html'
RULES = {
    'version': 'published-2026-10-26', 'source': SOURCE,
    'runs_per_version': 3,
    'automated_weights': {'live_play': .80, 'skill_quality': .10, 'token_efficiency': .10},
    'stage2_weights': {'stage1': .70, 'expert': .30}, 'stage2_top_teams': 10,
    'tokens_per_month_full': 500_000, 'tokens_per_month_zero': 3_000_000,
    'early_exit_efficiency_cap': 50, 'career_months': 48,
    'quality_input': 'Organiser assessment of SKILL.md; never a local self-awarded score',
    'notice': 'Local development reference only; original results are never modified',
}


def _number(value, low=0, high=math.inf):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if math.isfinite(value) and low <= value <= high else None


def run_components(ending_score=None, token_usage=None):
    """Keep missing usage distinct from zero cost; never infer an official total."""
    ending = ending_score if isinstance(ending_score, Mapping) else {}
    usage = token_usage if isinstance(token_usage, Mapping) else {}
    quantitative = _number(ending.get('quantitative_score'), high=100)
    months = _number(ending.get('survival_months'), low=1, high=48)
    months = months if months is not None and int(months) == months else None
    total = _number(usage.get('total_tokens'), low=1)
    per_month = total / months if total is not None and months is not None else None
    efficiency = 0.0
    if per_month is not None:
        efficiency = max(0.0, min(100.0, 100 * (3_000_000 - per_month) / 2_500_000))
        if months < 48:
            efficiency = min(50.0, efficiency)
    return {'rules_version': RULES['version'], 'scope': 'single_run_development_reference',
            'quantitative_score': quantitative, 'survival_months': months,
            'reported_total_tokens': total, 'usage_available': total is not None,
            'tokens_per_month': per_month, 'token_efficiency_score': efficiency,
            'early_exit_cap_applied': months is not None and months < 48,
            'skill_quality_score': None, 'automated_version_score': None,
            'legacy_partial_used': False, 'official_score_claimed': False,
            'notice': ('Reported usage missing; published efficiency reference is zero, not zero consumption'
                       if total is None else RULES['notice'])}


def version_fingerprint(manifest):
    """Unknown versions cannot silently become a comparable cohort."""
    if isinstance(manifest, Mapping) and (manifest.get('evaluation_representative') is False or manifest.get('recovery_lineage')):
        return None
    if not isinstance(manifest, Mapping):
        return None
    digest, model, environment = (manifest.get(key) for key in ('strategy_digest', 'model', 'environment'))
    artifact = manifest.get('submission_artifact_digest')
    if not isinstance(artifact, str) or not artifact:
        return None
    if not isinstance(digest, str) or not digest or not isinstance(model, str) or not model:
        return None
    if not isinstance(environment, Mapping) or not environment.get('python'):
        return None
    packages = environment.get('packages')
    required = ('career-emulator-engine', 'career-emulator-techarena', 'jiuwenswarm', 'fastmcp')
    if not isinstance(packages, Mapping) or not all(packages.get(key) for key in required):
        return None
    # Execution mode is part of the comparison; historical proxies are not interchangeable.
    if not isinstance(manifest.get('execution_guard'), Mapping):
        return None
    return json.dumps({'strategy': digest, 'artifact': artifact, 'model': model, 'environment': environment,
                       'execution_guard': manifest['execution_guard']}, sort_keys=True, separators=(',', ':'))


def aggregate_version(runs: Sequence[Mapping], skill_quality_score=None):
    """Estimate exactly three distinct comparable runs, including failed careers."""
    if len(runs) != 3:
        raise ValueError('Exactly three runs are required; do not select a best run')
    identities = [row.get('id') for row in runs]
    if not all(isinstance(value, str) and value for value in identities) or len(set(identities)) != 3:
        raise ValueError('Three distinct run identities are required')
    fingerprints = [version_fingerprint(row.get('manifest')) for row in runs]
    if not all(fingerprints) or len(set(fingerprints)) != 1:
        raise ValueError('Design, model, environment and execution mode must match and be recorded')
    components = [run_components(row.get('ending_score'), row.get('token_usage')) for row in runs]
    if any(row['quantitative_score'] is None or row['survival_months'] is None for row in components):
        raise ValueError('Each run needs an actual ending score and survival length; interruption is not an ending')
    quality = None if skill_quality_score is None else _number(skill_quality_score, high=100)
    if skill_quality_score is not None and quality is None:
        raise ValueError('An externally supplied quality score must be within 0 to 100')
    live = mean(row['quantitative_score'] for row in components)
    efficiency = mean(row['token_efficiency_score'] for row in components)
    known = .8 * live + .1 * efficiency
    return {'rules_version': RULES['version'], 'scope': 'three_run_development_reference',
            'run_ids': identities, 'live_play_mean': live, 'token_efficiency_mean': efficiency,
            'skill_quality_score': quality, 'known_weighted_contribution': known,
            'automated_version_estimate': None if quality is None else known + .1 * quality,
            'official_score_claimed': False, 'legacy_partial_used': False,
            'notice': 'Local estimate; official cohort, quality assessment and rounding are organiser-controlled'}
