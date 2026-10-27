"""Run the pinned, unmodified official validator; this command never starts a model."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def official_checkout(root=ROOT):
    reference = root / '.career_sim_runner/official_reference'
    pointer = reference / 'active.json'
    if not pointer.is_file():
        vendored = root / 'vendor/official_runner/00b084a88732d81e595db88b26dde90d44e72d87'
        if (vendored / 'career_sim_runner/validate.py').is_file():
            return vendored.resolve()
        raise ValueError('Pinned official validator is unavailable; restore vendor/official_runner from this repository')
    record = json.loads(pointer.read_text(encoding='utf-8'))
    path = Path(record['path']).resolve()
    if not path.is_relative_to(reference.resolve()) or not (path / 'career_sim_runner/validate.py').is_file():
        raise ValueError('Official validator reference is unavailable or outside the managed directory')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--submission', default='solution')
    args = parser.parse_args()
    submission = Path(args.submission)
    if not submission.is_absolute():
        submission = ROOT / submission
    manifest = json.loads((submission / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('mode') != 'agent':
        print('overall_ok=False\n[FAIL] competition-mode: only agent mode is permitted')
        return 1
    return subprocess.run([sys.executable, '-X', 'utf8', '-m', 'career_sim_runner',
                           'validate', '--submission', str(submission.resolve())], cwd=official_checkout()).returncode


if __name__ == '__main__':
    raise SystemExit(main())
