"""Reproduce the analysis using only the six local event logs (no network).

Run: python3 analyze.py
Outputs: analysis_data.json, evidence.txt, monthly.csv, actions.csv,
reviews.csv, maxima.csv, plateaus.csv, wealth.csv, risk_rises.csv, rule_fit.csv.
An action delta spans its pre-action observation to the next observation;
month/review transitions are explicitly labelled and are not isolated effects.
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

KEYS = ('health', 'dignity', 'skill', 'network', 'output', 'wealth', 'energy', 'duration_in_level')
# Literal HR small-talk lines printed by the game (Chinese in engine 1.0.5); keep them verbatim to match the feed.
TIERS = [('雷全要炸', 'DETONATE'), ('自求多福', 'critical'),
         ('积攒了不少风险', 'high'), ('有点风险', 'some'), ('干得还不错', 'calm')]


def parse(path):
    obs, acts, pending, last = [], [], [], None
    for line in path.read_text().splitlines():
        e = json.loads(line)
        p = e.get('payload', {})
        if p.get('delta_kind') != 'custom':
            continue
        d = p.get('delta', {})
        if e['kind'] == 'tool_result' and str(d.get('tool_name', '')).endswith('observe'):
            o = json.loads(d['raw_output']['result'])
            o['_seq'] = e['seq']
            obs.append(o)
            for a in pending:
                a['after'] = o['current_state']['status']
                a['after_month'] = o['current_state']['time']['current_month']
                a['after_seq'] = e['seq']
                a['after_events'] = o.get('events', '')
                a['delta'] = {k: a['after'][k] - a['before'][k] for k in KEYS}
            pending = []
            last = o
        elif e['kind'] == 'tool_call' and d.get('tool_call', {}).get('name', '').endswith('take_action') and last:
            args = json.loads(d['tool_call']['arguments'])
            choice = int(args['choice'])
            ch = next((c for c in last.get('choices', []) if c['choice'] == choice), None)
            a = dict(seq=e['seq'], before_seq=last['_seq'], month=last['current_state']['time']['current_month'],
                     before=last['current_state']['status'], event=last.get('current_event', {}),
                     choice=choice, chosen=ch, choices=last.get('choices', []))
            a['quarterly'] = bool(ch and ('energy_cost' in ch or 'status_updates' in ch))
            acts.append(a)
            pending.append(a)
    months = {}
    for o in obs:
        m = o['current_state']['time']['current_month']
        r = months.setdefault(m, dict(first=o['current_state']['status'], last=None, events=[], sequences=[]))
        r['last'] = o['current_state']['status']
        r['sequences'].append(o['_seq'])
        ev = o.get('events', '')
        if ev and ev not in r['events']:
            r['events'].append(ev)
    for m, r in months.items():
        ev = '\n'.join(r['events'])
        r['tier'] = next((v for k, v in TIERS if k in ev), '-')
        r['grade'] = ','.join(sorted(set(re.findall(r'bonus \(([SABCD])\)', ev))))
        r['promo'] = 'Promotion notice' in ev
    return dict(observations=obs, actions=acts, months=months)


def ranges(ms):
    out = []
    for m in sorted(set(ms)):
        if out and out[-1][-1] + 1 == m:
            out[-1].append(m)
        else:
            out.append([m])
    return ','.join(str(x[0]) if len(x) == 1 else f'{x[0]}–{x[-1]}' for x in out)


def main():
    games = {p.name.split('-')[0]: parse(p) for p in sorted(Path('runs').glob('*.events.jsonl'))}
    if not games:
        raise SystemExit('no runs/*.events.jsonl found; nothing written')
    Path('analysis_data.json').write_text(json.dumps(games, ensure_ascii=False, indent=2))
    monthly, actions, reviews, maxima, plateaus, wealth, risk_rises, fit, out = ([] for _ in range(9))
    for g, data in games.items():
        out.append('\n' + g.upper())
        for m, r in data['months'].items():
            s = r['last']
            monthly.append(dict(game=g, month=m, **s, tier=r['tier'], grade=r['grade'], promoted=r['promo']))
            out.append(f"m{m:02} {s['level']} " + ' '.join(f'{k[0].upper()}{s[k]}' for k in KEYS[:6])
                       + f" {r['tier']} {r['grade']} {'PROMO' if r['promo'] else ''}")
        out.append('MAXIMA: all observations at the indicated level; months containing max')
        by_level = defaultdict(list)
        for o in data['observations']:
            by_level[o['current_state']['status']['level']].append(o)
        for level, os in by_level.items():
            cols = []
            row = dict(game=g, level=level)
            for k in ('skill', 'network', 'output'):
                mx = max(o['current_state']['status'][k] for o in os)
                ms = [o['current_state']['time']['current_month'] for o in os if o['current_state']['status'][k] == mx]
                cols.append(f'{k}={mx}@{ranges(ms)}')
                row[k + '_max'] = mx
                row[k + '_max_seen_months'] = ranges(ms)
                end_ms = [m for m, r in data['months'].items() if r['last']['level'] == level and r['last'][k] == mx]
                row[k + '_max_last_obs_months'] = ranges(end_ms)
                run = []
                for m, r in data['months'].items():
                    s = r['last']
                    if s['level'] == level and (not run or (run[-1][0] + 1 == m and run[-1][1] == s[k])):
                        run.append((m, s[k]))
                    else:
                        if len(run) >= 2:
                            plateaus.append(dict(game=g, level=level, stat=k, value=run[0][1], start=run[0][0], end=run[-1][0]))
                        run = [(m, s[k])] if s['level'] == level else []
                if len(run) >= 2:
                    plateaus.append(dict(game=g, level=level, stat=k, value=run[0][1], start=run[0][0], end=run[-1][0]))
            out.append(level + ' ' + ' '.join(cols))
            maxima.append(row)
        out.append('REVIEWS: previous month last / state before review-triggering action / after')
        for m in range(6, 49, 6):
            if m not in data['months']:
                continue
            r = data['months'][m]
            # Reviews first appear on entry into month 6n, after the final story
            # of month 6n-1, BEFORE the quarterly actions in month 6n.
            rev = next((a for a in data['actions'] if a.get('after_month') == m and 'Half-year performance bonus' in a.get('after_events', '')), None)
            prev = data['months'][m-1]['last']
            fmt = lambda s: f"{s['level']}:{s['skill']}/{s['network']}/{s['output']} H{s['health']} D{s['dignity']} W{s['wealth']} T{s['duration_in_level']}"
            out.append(f"m{m}: {fmt(prev)} | {fmt(rev['before']) if rev else 'NO REVIEW'} | {fmt(r['last'])} {r['grade']} promo={r['promo']}")
            assert rev is not None
            row = dict(game=g, review_month=m, grade=r['grade'], promoted=r['promo'], seq=rev['seq'],
                       action=rev['chosen']['action'], event=rev['event'].get('title', ''))
            for prefix, s in [('previous_month_last', prev), ('before_final_story', rev['before']), ('review_entry', rev['after'])]:
                row.update({prefix + '_' + k: v for k, v in s.items()})
            reviews.append(row)
            # A deliberately descriptive sparse separator, not an identified
            # engine formula. L1 uses entry stats to include the final story;
            # the other levels use the last observable pre-transition input.
            level = rev['before']['level']
            if level == 'L1':
                predicted = rev['after']['network'] >= 3 and rev['after']['output'] >= 3
                rule = 'entry Network>=3 and Output>=3'
            else:
                key, threshold = {'L2': ('network', 6), 'L3': ('output', 16),
                                  'L4': ('skill', 90), 'L5': ('skill', 130)}[level]
                predicted = prev[key] >= threshold
                rule = f'previous-month {key}>={threshold}'
            fit.append(dict(game=g, review_month=m, level=level, rule=rule,
                            predicted=predicted, actual=r['promo'], correct=predicted == r['promo']))
        for a in data['actions']:
            if 'delta' not in a:
                continue
            actions.append(dict(game=g, month=a['month'], level=a['before']['level'], seq=a['seq'],
                                quarterly=a['quarterly'], event=a['event'].get('title', ''),
                                choice=a['choice'], action=(a['chosen'] or {}).get('action', ''),
                                advertised=json.dumps((a['chosen'] or {}).get('status_updates'), ensure_ascii=False),
                                after_month=a['after_month'], **a['delta']))
            if not a['quarterly'] and a['delta']['wealth']:
                wealth.append(dict(game=g, month=a['month'], seq=a['seq'], event=a['event'].get('title', ''),
                                   action=a['chosen']['action'], observed_delta=a['delta']['wealth'],
                                   after_month=a['after_month'], isolated=a['month'] == a['after_month'],
                                   other_events=a.get('after_events', '')))
        rank = {'-': -1, 'calm': 0, 'some': 1, 'high': 2, 'critical': 3, 'DETONATE': 4}
        previous = '-'
        for m, r in data['months'].items():
            if previous != '-' and rank[r['tier']] > rank[previous]:
                aa = [a for a in data['actions'] if a['month'] == m-1]
                risk_rises.append(dict(game=g, month=m, old_tier=previous, new_tier=r['tier'],
                                       preceding_actions=json.dumps([dict(seq=a['seq'], event=a['event'].get('title', ''),
                                                                         choice=a['choice'], action=a['chosen']['action']) for a in aa], ensure_ascii=False)))
            previous = r['tier']
    assert len(reviews) == 42
    assert all(r['correct'] for r in fit)
    assert all(len(d['actions']) == sum('delta' in a for a in d['actions']) for d in games.values())
    for name, rows in [('monthly.csv', monthly), ('actions.csv', actions), ('reviews.csv', reviews),
                       ('maxima.csv', maxima), ('plateaus.csv', plateaus), ('wealth.csv', wealth),
                       ('risk_rises.csv', risk_rises), ('rule_fit.csv', fit)]:
        with open(name, 'w') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    Path('evidence.txt').write_text('\n'.join(out) + '\n')
    print(f'{len(games)} games, {len(monthly)} observed months, {len(actions)} actions, {len(reviews)} reviews; descriptive fit 42/42.')


if __name__ == '__main__':
    main()
