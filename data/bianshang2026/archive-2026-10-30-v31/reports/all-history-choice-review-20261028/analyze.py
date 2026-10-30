"""Rebuild historical public evidence across known local and collaborator log roots."""
from pathlib import Path
import json
from collections import defaultdict,Counter
HERE=Path(__file__).resolve().parent
ROOT=Path(r'<PROJECT>')
source=(ROOT/'docs/resource-growth-20261028/collect.py').read_text(encoding='utf-8')
source=source[:source.index('# Link remote CSV')]
source=source.replace("report = load(folder / 'score_report.json')", "report = load(folder / 'score_report.json') if (folder / 'score_report.json').is_file() else load(folder / 'checkpoint.json') if (folder / 'checkpoint.json').is_file() else {}")
source=source.replace("'before_source': run['last_observation_source']", "'before_source': run['last_observation_source'], 'event_details': previous.get('current_event'), 'menu': previous.get('choices'), 'source_environment': environment")
source=source.replace("rglob('score_report.json')", "rglob('events-*.jsonl')")
source=source.replace("raw_runs = [run for folder", "external = Path(r'<USER_HOME>\\Documents\\xwechat_files\\wxid_mvp05f8c22v922_7dfd\\msg\\file\\2026-10\\career-sim-outputs-2026-10-20')\nfolders.update(p.parent for p in external.rglob('events-*.jsonl'))\nraw_runs = [run for folder")
exec(compile(source,'historical_public_collector','exec'))
groups=defaultdict(list)
stories=[]
for run in runs.values():
    for a in run['actions']:
        if a['kind']!='story':continue
        row={**a,'session_id':run['session_id'],'environment':a['source_environment']}
        key=json.dumps([row['environment'],row['level'],row['event_details'],row['menu']],sort_keys=True,ensure_ascii=False)
        groups[key].append(row);stories.append(row)
different=[g for g in groups.values() if len({r['action'] for r in g})>1]
same=[g for g in groups.values() if len(g)>1 and len({r['action'] for r in g})==1]
env={}
for e in sorted({r['environment'] for r in stories}):
    gs=[g for g in groups.values() if g[0]['environment']==e]
    env[e]={'sessions':sum(r['environment']==e for r in runs.values()),'story_actions':sum(r['environment']==e for r in stories),'groups':len(gs),'different_choice_groups':sum(len({a['action'] for a in g})>1 for g in gs)}
result={'source_folders':len(raw_runs),'distinct_sessions':len(runs),'paired_actions':sum(len(r['actions']) for r in runs.values()),'story_actions':len(stories),'matched_groups':len(groups),'different_choice_groups':len(different),'same_choice_groups':len(same),'environments':env,'excluded_conflicts':conflicts,'issues':dict(Counter(i['kind'] for r in runs.values() for i in r['issues'])),'folders_without_session':[str(f) for f in folders if not any(r['folder']==str(f) for r in raw_runs)]}
(HERE/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
(HERE/'runs.json').write_text(json.dumps(list(runs.values()),ensure_ascii=False,indent=2),encoding='utf-8')
(HERE/'comparisons.json').write_text(json.dumps(different,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False))
for term in ('keeps handing','Choosing a stack','One conference','certification','credited','idea is pitched','senior architect','offsite'):
    matched=[g for g in different if term.lower() in g[0]['event'].lower()]
    print('TOPIC',term)
    for g in matched:
        acc=defaultdict(list)
        for a in g:
            if a['same_month'] and a['same_level']:acc[a['action']].append(a)
        if len(acc)<2:continue
        print(json.dumps({'env':g[0]['environment'],'role':g[0]['level'],'event':g[0]['event_details'],'options':[{'action':name,'n':len(v),'sessions':len({a['session_id'] for a in v}),'mean':{k:round(sum(a['delta'].get(k,0) for a in v)/len(v),2) for k in ('skill','network','output','health')},'vectors':dict(Counter(str([a['delta'].get(k) for k in ('skill','network','output','health')]) for a in v))} for name,v in acc.items()]},ensure_ascii=False))
