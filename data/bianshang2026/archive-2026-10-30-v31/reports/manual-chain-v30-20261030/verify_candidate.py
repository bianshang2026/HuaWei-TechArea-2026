from pathlib import Path
import json,os,shutil,subprocess,sys
ROOT=Path(r'<PROJECT>');HERE=Path(__file__).parent;stage=HERE/'verification-project'
stage.mkdir(exist_ok=True)
for n in ['career_sim_runner','tests','dashboard']:
 shutil.copytree(ROOT/n,stage/n,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.pytest_cache'))
shutil.copytree(HERE/'candidate',stage/'solution',dirs_exist_ok=True);shutil.copy2(ROOT/'pyproject.toml',stage/'pyproject.toml')
if (HERE/'validation.json').exists() and not (HERE/'first-validation-attempt.json').exists():
 shutil.copy2(HERE/'validation.json',HERE/'first-validation-attempt.json')
env={**os.environ,'PYTHONUTF8':'1','PYTHONDONTWRITEBYTECODE':'1','CAREER_EXECUTION_GUARD':'0'}
results={'new_model_calls':0,'new_simulator_actions':0,'candidate_model_execution':'not_tested','promotion_effect':'not_tested'}
def run(name,args,cwd,expected=0):
 r=subprocess.run(args,cwd=cwd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90)
 results[name]={'exit_code':r.returncode,'output':r.stdout+r.stderr}
 (HERE/'validation.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
 print(name,r.returncode,(r.stdout+r.stderr)[-1300:],flush=True)
 assert r.returncode==expected,name
tests=['test_plan_evidence_v27.py','test_choice_feedback_v28.py','test_execution_acceptance.py','test_feedback_v24.py']
run('existing_functional_checks',[sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider',*[f'tests/{n}' for n in tests]],stage)
official=ROOT/'vendor/official_runner/00b084a88732d81e595db88b26dde90d44e72d87'
code='from pathlib import Path; from career_sim_runner.validate import validate_submission; import json; r=validate_submission(Path('+repr(str(HERE/'candidate'))+'),require_presentation=False); print(json.dumps(r.to_dict())); raise SystemExit(0 if r.ok else 1)'
run('pinned_official_local_structure',[sys.executable,'-B','-c',code],official)
run('pinned_official_final',[sys.executable,'-B',str(ROOT/'scripts/validate_current_official.py'),'--submission',str(HERE/'candidate')],ROOT,1)
assert 'presentation.mp4' in results['pinned_official_final']['output']
assert 'FAIL' not in '\n'.join(l for l in results['pinned_official_final']['output'].splitlines() if 'presentation' not in l.lower())
print('no model or game calls; behaviour and outcome unvalidated')
