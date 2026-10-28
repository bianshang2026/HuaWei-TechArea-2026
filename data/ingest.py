"""Copy finished local games into data/, with local paths removed, and update data/games.csv.

Usage (from the repository root):
  python3 data/ingest.py --owner <GitHub name> --version <label> --kit <official kit commit> \
      --engine <engine version> --data <dataset version> --model "<model and key source>" \
      [--events] [--note "<text>"] <output dir> [<output dir> ...]

Each <output dir> is one game's folder under .career_sim_runner/<instance>/outputs/<team>/ and must
contain score_report.json and events-*.jsonl. The script writes
data/<owner>/<date>-<version>/<run id>/score_report.json (and events.jsonl.gz with --events), then
adds or replaces that game's row in data/games.csv. It reads only the folders given and writes only
inside data/. It refuses to write a file that still contains a local path or the local account name.
"""
import argparse
import csv
import getpass
import gzip
import json
import re
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent
COLUMNS = ['owner', 'version', 'run_id', 'date', 'kit', 'engine', 'data', 'model', 'outcome',
           'months', 'score', 'level', 'grades', 'input_tokens', 'output_tokens', 'events', 'note']
# Local paths in plain or JSON-escaped form: Windows drive and network paths first (so that
# C:/Users/name is replaced whole), then home directories, temporary folders and ~/ paths.
SEP = r'(?:\\\\|\\|/|\\/)'
LOCAL_PATHS = [
    (re.compile(r'[A-Za-z]:' + SEP + r'(?:Users' + SEP + r')?[^\\/"\s]+'), '<drive>'),
    # Network paths: \\host\share plain, or \\\\host\\share JSON-escaped; never an escaped newline.
    (re.compile(r'(?<!\\)\\\\[\w.-]+\\(?!\\)[^\\/"\s]+'
                r'|(?<!\\)\\\\\\\\[\w.-]+\\\\(?!\\)[^\\/"\s]+'), '<network>'),
    (re.compile(SEP + r'(?:Users|home)' + SEP + r'[^/"\s\\]+'), '<home>'),
    (re.compile(SEP + r'(?:private' + SEP + r')?tmp' + SEP + r'[^"\s\\]+'), '<tmp>'),
    (re.compile(r'(?<![\w/])~(?:/|\\/)[^"\s\\]*'), '<home>'),
]
SAFE_NAME = re.compile(r'[A-Za-z0-9][\w.-]*')
RUN_ID = re.compile(r'\d{8}T\d{6}Z')


URL = re.compile(r'https?://[^\s"\'<>]+')


def _outside_urls(text, fn):
    """Apply fn to the parts of text that are not URLs; a URL path is not a local path."""
    parts, last = [], 0
    for m in URL.finditer(text):
        parts += [fn(text[last:m.start()]), m.group(0)]
        last = m.end()
    return ''.join(parts + [fn(text[last:])])


def _scrub_plain(text):
    for pattern, replacement in LOCAL_PATHS:
        text = pattern.sub(replacement, text)
    return text


def scrub(text):
    return _outside_urls(text, _scrub_plain)


def problem(text):
    """Return why text must not be written, or None."""
    found = []
    _outside_urls(text, lambda part: found.extend(p for p, _ in LOCAL_PATHS if p.search(part)) or part)
    if found:
        return 'a local path remains'
    # Shell output such as a directory listing can carry the account name outside any path.
    user = getpass.getuser()
    if len(user) >= 3 and re.search(rf'\b{re.escape(user)}\b', text):
        return 'it contains the local account name; leave this file out'
    return None


def check_clean(text, label):
    reason = problem(text)
    if reason:
        sys.exit(f'refusing to write {label}: {reason}')


def safe_input(path, run_dir):
    """Exit unless path is a regular file (not a symlink) inside the game's own output folder."""
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(run_dir):
        sys.exit(f'refusing to read {path}: inputs must be regular files inside the game folder')
    return path


def safe_target(path):
    """Exit unless path, and every existing component of it, stays inside data/ and is not a symlink."""
    if path.is_symlink() or not path.resolve().is_relative_to(DATA):
        sys.exit(f'refusing to write outside data/ or through a symlink: {path}')


def observations(events_file):
    """Yield the decoded result of every observe call, in order."""
    for line in events_file.read_text(encoding='utf-8').splitlines():
        delta = json.loads(line).get('payload', {}).get('delta', {})
        if str(delta.get('tool_name', '')).endswith('observe'):
            try:
                yield json.loads(delta['raw_output']['result'])
            except (KeyError, TypeError, ValueError):
                continue


def review_grades_and_level(events_file):
    grades, seen, level = [], set(), ''
    for obs in observations(events_file):
        state = (obs or {}).get('current_state') or {}
        level = (state.get('status') or {}).get('level', level)
        month = (state.get('time') or {}).get('current_month')
        feed = obs.get('events') or ''
        found = re.search(r'Half-year performance bonus \(([A-E])\)', feed)
        if found and month not in seen:
            seen.add(month)
            grades.append(found.group(1))
    return ' '.join(grades), level


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ('owner', 'version', 'kit', 'engine', 'data', 'model'):
        ap.add_argument('--' + name, required=True)
    ap.add_argument('--events', action='store_true', help='also store the compressed event log')
    ap.add_argument('--note', default='')
    ap.add_argument('dirs', nargs='+', type=Path)
    args = ap.parse_args()
    if not SAFE_NAME.fullmatch(args.owner) or not SAFE_NAME.fullmatch(args.version):
        ap.error('--owner and --version must start with a letter or digit and contain only letters, '
                 'digits, ".", "_" and "-"')
    for name in ('model', 'note', 'kit', 'engine', 'data'):
        check_clean(getattr(args, name), f'--{name}')

    table = DATA / 'games.csv'
    safe_target(table)
    rows = list(csv.DictReader(table.open(encoding='utf-8'))) if table.exists() else []
    # Pass 1 reads and checks every game; nothing is written unless the whole batch passes.
    plans = []
    for folder in args.dirs:
        run_id = folder.resolve().name
        if not RUN_ID.fullmatch(run_id):
            sys.exit(f'{folder}: expected a game output folder named like 20261027T205113Z')
        run_dir = folder.resolve()
        report = json.loads(safe_input(folder / 'score_report.json', run_dir).read_text(encoding='utf-8'))
        events = safe_input(next(folder.glob('events-*.jsonl')), run_dir)
        ending = report.get('ending_score') or {}
        usage = report.get('token_usage') or {}
        date = f'{run_id[:4]}-{run_id[4:6]}-{run_id[6:8]}'
        grades, level = review_grades_and_level(events)
        dims = {d.get('name'): d.get('raw_value') for d in ending.get('dimensions') or []}
        if dims.get('level') is not None:
            level = f"L{int(dims['level'])}"
        clean_report = scrub(json.dumps(report, ensure_ascii=False, indent=2))
        check_clean(clean_report, f'{run_id}/score_report.json')
        clean_events = None
        if args.events:
            clean_events = scrub(events.read_text(encoding='utf-8'))
            check_clean(clean_events, f'{run_id}/events.jsonl.gz')
        out = DATA / args.owner / f'{date}-{args.version}' / run_id
        for target in (out.parent.parent, out.parent, out, out / 'score_report.json', out / 'events.jsonl.gz'):
            safe_target(target)
        row = {'owner': args.owner, 'version': args.version, 'run_id': run_id, 'date': date,
               'kit': args.kit, 'engine': args.engine, 'data': args.data, 'model': args.model,
               'outcome': ending.get('outcome') or report.get('termination_reason') or '',
               'months': ending.get('survival_months', ''), 'score': ending.get('quantitative_score', ''),
               'level': level, 'grades': grades, 'input_tokens': usage.get('input_tokens', ''),
               'output_tokens': usage.get('output_tokens', ''), 'events': '', 'note': args.note}
        row = {k: scrub(str(v)) for k, v in row.items()}
        check_clean(' '.join(row.values()), f'{run_id} row in games.csv')
        plans.append((out, clean_report, clean_events, row))

    # Pass 2 writes.
    for out, clean_report, clean_events, row in plans:
        out.mkdir(parents=True, exist_ok=True)
        safe_target(out)
        (out / 'score_report.json').write_text(clean_report + '\n', encoding='utf-8')
        if clean_events is not None:
            # mtime=0 keeps the archive identical when the same game is ingested again.
            with open(out / 'events.jsonl.gz', 'wb') as raw, \
                    gzip.GzipFile(filename='', mode='wb', fileobj=raw, compresslevel=9, mtime=0) as fh:
                fh.write(clean_events.encode('utf-8'))
        # Record what is actually stored, including an event log kept from an earlier run.
        row['events'] = 'yes' if (out / 'events.jsonl.gz').exists() else 'no'
        rows = [r for r in rows if not (r['owner'] == row['owner'] and r['run_id'] == row['run_id'])] + [row]
        print(f"{row['run_id']}: {row['score']} {row['outcome']} {row['level']} -> {out.relative_to(DATA)}")

    rows.sort(key=lambda r: (r['date'], r['run_id']))
    safe_target(table)
    with table.open('w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
