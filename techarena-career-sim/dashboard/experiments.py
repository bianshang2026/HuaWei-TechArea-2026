"""Read-only experiment comparison and public trace summaries."""
import hashlib
import json
from pathlib import Path

from career_sim_runner.harness import analyze_events
from career_sim_runner.competition_scoring import run_components


def load_experiments(root: Path) -> list[dict]:
    outputs = root / '.career_sim_runner/career_emu/outputs'
    directories = {p.parent for pattern in ('run_manifest.json', 'score_report.json') for p in outputs.rglob(pattern)}
    entries = []
    for directory in sorted(directories, key=lambda p: p.stat().st_mtime, reverse=True)[:100]:
        def read(name):
            try:
                return json.loads((directory / name).read_text(encoding='utf-8'))
            except (OSError, ValueError):
                return {}
        manifest = read('run_manifest.json')
        report = read('score_report.json')
        checkpoint = read('checkpoint.json')
        relative = directory.relative_to(outputs).as_posix()
        event_paths = sorted(directory.glob('events-*.jsonl'))
        analysis = read('analysis.json')
        if not analysis and event_paths:
            # Legacy evidence is interpreted, never overwritten or assigned a fake version.
            analysis = analyze_events(event_paths[-1])
        entries.append({'id': hashlib.sha256(relative.encode()).hexdigest()[:20],
                        'label': relative, 'manifest': manifest, 'legacy': not bool(manifest),
                        'ending_score': report.get('ending_score') or checkpoint.get('ending_score'),
                        'token_usage': report.get('token_usage') or checkpoint.get('usage'),
                        'status': checkpoint.get('status') or manifest.get('status') or ('finished' if report else 'unknown'),
                        'stop_status': checkpoint.get('stop_status'),
                        'termination_reason': report.get('termination_reason') or checkpoint.get('termination_reason'),
                        'analysis': analysis, 'billing': read('billing.json'),
                        'scoring_reference': run_components(report.get('ending_score') or checkpoint.get('ending_score'),
                                                            report.get('token_usage') or checkpoint.get('usage')),
                        'score_source': 'bound_simulator_session' if manifest and report.get('session_id') else 'legacy_report_not_reverified'})
    return entries
