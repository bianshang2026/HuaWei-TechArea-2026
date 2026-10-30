"""Local feedback adapter; the checker itself ships inside the participant Skill."""
import importlib.util
import json
from pathlib import Path

from career_sim_runner.harness import atomic_json


class LiveGuard:
    def __init__(self, log_dir):
        self.log_dir = Path(log_dir)
        source = self.log_dir / 'strategy_snapshot/skills/review-and-correct/scripts/public_guard.py'
        self.guard = None
        self.failed = False
        self.last_signature = None
        self.written_warnings = 0
        if source.is_file():
            spec = importlib.util.spec_from_file_location('career_public_guard', source)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self.guard = module.PublicGuard()
            for path in sorted(self.log_dir.glob('events-*.jsonl')):
                for line in path.read_text(encoding='utf-8').splitlines():
                    if line.strip():
                        self.guard.feed(json.loads(line))
            self.written_warnings = len(self.guard.warnings)
            self._write()

    @property
    def prompt(self):
        if self.guard is None or self.failed:
            return ''
        path = str((self.log_dir / 'guard_feedback.json').resolve())
        return ('\nLocal public-evidence feedback is automatically maintained at ' + json.dumps(path) +
                '. Before quarterly spending, read this JSON once using the general file/code tool; '
                'refresh on a correction trigger. Do not transcribe observations or maintain another ledger. '
                'Check session/month/event and offered choices match your observation; stale feedback is not authority. '
                'Use candidate_checks, next_review and development_context when present to revise the next choice; also consult on a level change. '
                'These are strategy-policy checks, not official rules. This feedback does not intercept actions. '
                'If unavailable, use review-and-correct/scripts/public_guard.py with public observations as described in the Skill.')

    def _write(self):
        report = self.guard.report()
        signature = (report['revision'], report['warning_count'], report['feedback_read_requests'])
        if signature == self.last_signature:
            return
        atomic_json(self.log_dir / 'guard_feedback.json', report)
        with (self.log_dir / 'guard_checks.jsonl').open('a', encoding='utf-8') as handle:
            for warning in self.guard.warnings[self.written_warnings:]:
                handle.write(json.dumps(warning, ensure_ascii=False) + '\n')
        self.written_warnings = len(self.guard.warnings)
        self.last_signature = signature

    def feed(self, row):
        if self.guard is None or self.failed:
            return
        try:
            self.guard.feed(row)
            self._write()
        except Exception as exc:
            self.failed = True
            # Do not let diagnostic failure interrupt gameplay or scoring.
            try:
                atomic_json(self.log_dir / 'guard_status.json', {'status': 'failed', 'error_type': type(exc).__name__})
            except OSError:
                pass
