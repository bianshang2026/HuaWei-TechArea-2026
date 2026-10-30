from pathlib import Path
from copy import deepcopy
import json,importlib.util,hashlib
HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('v31_audit',HERE/'candidate/skills/decision/scripts/decision_audit.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
d=json.loads((HERE.parent/'v30_review_20261030/analysis.json').read_text(encoding='utf-8'))
cases=[]
for line,goal,delta in [(58,'output',2),(62,'network',0),(68,'skill',1),(116,'output',0),(120,'network',0),(124,'health',2)]:
 a=next(a for a in d['actions'] if a['line']==line)
 p={'mode':'compact','before':a['before']['observation'],'after':a['after']['observation'],'choice':a['selected']['choice'],'action_result':a['receipt']['result']}
 old=deepcopy(p);r=mod.audit(p)
 assert p==old and r['net_changes'][goal]==delta and not r['official_action_executed']
 assert not r['inference_limits']['fixed_ceiling_established'] and not r['inference_limits']['risk_resolution_established']
 if line in (62,116,120):assert r['gain_checks'][goal]['assessment']=='shortfall'
 if line==68:assert r['month_changed']
 cases.append({'source_line':line,'input':p,'result':r})
(HERE/'public-replay.json').write_text(json.dumps({'cases':cases,'new_model_calls':0,'new_simulator_actions':0,'candidate_model_used_helper':'not_tested'},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'public_replay_cases':6,'passes':6,'material_shortfalls_detected':3,'new_model_calls':0}))
