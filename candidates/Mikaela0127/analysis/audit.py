"""Verify report inputs against the supplied helpers and print key evidence.

Reproduce: python3 analyze.py; python3 write_report.py; python3 audit.py
Only reads explicitly named local logs and generated artifacts.
"""
import contextlib
import csv
import io
import json
import re
import sys
from pathlib import Path

# timeline.py lives in the sibling tools/ directory.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import timeline


def triple(s):
    return tuple(s[k] for k in ('skill', 'network', 'output'))


data = json.loads(Path('analysis_data.json').read_text())
review_count = 0
for p in sorted(Path('runs').glob('*.events.jsonl')):
    g = p.name.split('-')[0]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        timeline.main(str(p))
    lines = out.getvalue().splitlines()
    assert len(lines) == len(data[g]['months'])
    for line in lines:
        m, level, health, dignity, skill, network, output, wealth, tier, grade = re.match(
            r'm\s*(\d+) (L\d+) H(-?\d+) D(-?\d+) S(-?\d+) N(-?\d+) O(-?\d+) W(-?\d+) \| (\S+)\s*([SABCD]?)', line).groups()
        r = data[g]['months'][m]
        assert r['last']['level'] == level
        assert [r['last'][k] for k in ('health', 'dignity', 'skill', 'network', 'output', 'wealth')] == list(map(int, (health, dignity, skill, network, output, wealth)))
        assert r['grade'] == grade and r['tier'] == tier
        assert r['promo'] == ('PROMO' in line)
        review_count += bool(grade)
    assert len(data[g]['observations']) == len(data[g]['actions']) + 1
assert review_count == 42

fits = list(csv.DictReader(open('rule_fit.csv')))
assert len(fits) == 42 and all(r['correct'] == 'True' for r in fits)
assert triple(data['g1']['months']['5']['last']) == triple(data['g2']['months']['5']['last']) == (9, 3, 3)
assert triple(data['g3']['months']['5']['last']) == (9, 1, 3)
assert data['g1']['months']['6']['promo'] and not data['g2']['months']['6']['promo']

print('Supplied timeline.py independently agrees on all 257 monthly samples and 42 review outcomes.')
print('Descriptive separator: 42/42; identical prior S/N/O have different outcomes at g1/g2 m6.')
for g, d in data.items():
    aa = [a for a in d['actions'] if a['before']['level'] == 'L4']
    if aa:
        story = sum(a['delta']['skill'] for a in aa if not a['quarterly'])
        quarterly = sum(a['delta']['skill'] for a in aa if a['quarterly'])
        print(f'{g} L4 Skill: stories {story:+}, quarterly {quarterly:+}, across {len(set(a["month"] for a in aa))} action months.')

explosion = [a for a in data['g6']['actions'] if 'Old landmines detonate' in a.get('after_events', '')]
assert len(explosion) == 1 and explosion[0]['month'] == 41
a = explosion[0]
assert (a['delta']['output'], a['delta']['dignity'], a['delta']['wealth']) == (-10, -3, -2)
print(f'g6 explosion: m41 seq {a["seq"]}, {a["chosen"]["action"]}; observed ΔO/D/W=-10/-3/-2.')
score = json.loads(Path('runs/g2-B.score.json').read_text())['ending_score']
assert score['survival_months'] == 12 and not score['completed']
assert next(x['raw_value'] for x in score['dimensions'] if x['name'] == 'wealth') == 0.7
assert 'Broke' in '\n'.join(data['g2']['months']['12']['events'])

report = Path('REPORT.md').read_text()
assert len(report.split()) <= 1200
for link in re.findall(r'\]\(([^)]+)\)', report):
    assert Path(link).is_file(), link
print(f'REPORT.md: {len(report.split())} words, all local evidence links resolve.')
