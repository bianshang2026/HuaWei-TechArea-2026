from pathlib import Path
import json,shutil,hashlib
ROOT=Path(r'<PROJECT>');HERE=Path(__file__).parent
source=ROOT/'strategy_candidates/v29-execution-first-20261030';dest=HERE/'candidate'
assert not dest.exists();shutil.copytree(source,dest)
def change(rel,old,new):
 p=dest/rel;s=p.read_text(encoding='utf-8');assert old in s,rel;p.write_text(s.replace(old,new,1),encoding='utf-8')
chain='''## Own a result across the six-month window

Use each actual six-month review window to seek the earliest sustainable advancement at the observed role. At the opening, identify a useful result, support needed and the first available opportunity to get manager alignment. Take feasible real ownership; the role description is a responsibility baseline, not a ban on supported development. During the window, advance existing commitments, resolve blockers and communicate verified progress. Near the actual last opportunity, prefer closing valuable work and making its evidence available over starting a new long-payback task that displaces promised delivery. Future benefits still matter, but explain how they justify the timing and cost.

Assess a choice as part of a live commitment, not an isolated stat trade. Distinguish proposed, committed, progressed, delivered, communicated and acknowledged using only current-run public evidence. A manager can be aligned before delivery; reporting does not create delivery or prove endorsement. When an offered option continues a live result, inspect its link to the latest outcome, remaining obligation and recipient. Where actual work is complete, compare a truthful result report or necessary handoff against opening another project. Do not always choose a project, always report, or invent an unoffered conversation.

Keep one primary commitment in delivery and the needed manager/dependency relationship in cooperation. Include the latest evidenced stage, next feasible step and acceptance condition; retain a second item only for a material blocker or linked duty. Update on completion, rejection, material harm or changed responsibility. Recover this concise state after context loss. Do not infer links solely from matching titles, invent a hidden project score, encode remembered story paths or reconstruct missing actions.

After an action, reconcile the returned result with its intended purpose before justifying the next commitment. Separate advertised change, success receipt, observed state, substantive outcome and recognition. A flat stat does not disprove useful work, and descriptive praise does not prove a stat increase. When an expected gain is missing, keep it unverified and compare another offered mechanism using this run's evidence; do not count it again as achieved.

'''
change('skills/decision/SKILL.md','## Make the plan operational',chain+'## Make the plan operational')
change('skills/decision/SKILL.md','Specify the current deliverable, applied capability, necessary cooperation, separate open concerns, literal feedback and the condition that changes the plan.','Specify the primary commitment and its evidenced stage/next step, applied capability, manager/dependency alignment, separate open concerns, literal feedback and the condition that changes the plan.')
change('skills/decision/SKILL.md','Risk protection names the actual concern, its next feasible response and reassessment evidence. Ordinary maintenance cannot absorb every development opportunity. Conversely, growth cannot keep pushing a due concrete risk response to later.',
'''Risk protection is continuous. At each quarterly allocation and material warning, review unresolved concerns, prior risk-adding choices and the next feasible matching protective response. Consider preventive maintenance before incidents, without inventing a hidden risk balance or a fixed maintenance quota. A concrete escalating danger takes priority over optional growth at its feasible opportunity. Track whether the response was merely selected, accepted or later supported by matching evidence; one defuse action is not proof that all risks are cleared. Hidden-risk maintenance does not by itself solve health, isolation, integrity or capability problems. An empty feed is not clearance. Ordinary maintenance still needs a purpose and opportunity-cost comparison.''')
change('skills/follow-through/SKILL.md','For an optional responsibility, explain why the stated time and dependencies fit current work.',
'''For a linked responsibility, name the active commitment, the latest evidenced stage and how this offered choice advances completion, acceptance or truthful manager awareness. If a result is already delivered, compare closing its communication/handoff with starting another task. If it is not delivered, reporting its status must not imply completion. Challenge a justification that counts advertised gains as already received or calls a title a result. Before an optional responsibility, explain why its stated time and dependencies fit current work and the remaining actual review opportunities.''')
change('skills/follow-through/SKILL.md','A specific due danger needs a response at its feasible opportunity or concrete changed evidence; ordinary repair cannot indefinitely crowd out all growth.',
'''At each allocation, consider preventive risk attention using this run's unresolved concerns and risk-adding choices. An escalating specific danger needs a matching feasible response before optional growth, or concrete changed evidence. A maintenance receipt, promotion or praise cannot close it by itself; health, cooperation, integrity and hidden-risk concerns need appropriate responses. Ordinary repair still has to justify its cost.''')
change('skills/decision/reference/current_plan.md','- delivery: one useful current-responsibility result and how to verify it.',
'- delivery: one primary useful commitment: target, evidenced stage, latest public evidence, next offered step and acceptance condition. Separate being assigned, progress and actual delivery. Do not add a raw transcript or claim completion from a receipt.')
change('skills/decision/reference/current_plan.md','- cooperation: the dependency, knowledge sharing or support needed for real work, not flattery or a target network number.',
'- cooperation: the necessary dependency and manager alignment: who needs what, latest actual progress/result communication, any acknowledgement and the next feasible contact. Communicating a result is distinct from delivering it; do not fabricate a report or endorsement.')
change('skills/decision/reference/current_plan.md','- protection: separately name unresolved credible concerns and the next feasible response; explicitly say unknown when evidence is missing.',
'- protection: separately name unresolved concerns, recent risk-adding choices, escalation evidence and the next feasible matching response. Consider prevention each quarter; unknown is not cleared. Keep action taken separate from verified resolution.')
change('skills/decision/reference/current_plan.md','- reassess: the specific public evidence or actual next review that will change this plan. Do not assume a review\'s order from the calendar alone.',
'- reassess: the next outcome/blocker/manager response that changes the plan, and the actual next review opportunity. Do not wait for formal review to notice displaced delivery, a flat expected gain or a worsening concern. Do not assume review order from the calendar alone.')
change('skills/decision/reference/choice_tradeoffs.md','## Respond to weak delivery without taking every task',
'''## Evaluate a commitment chain and its timing

At an actual six-month window opening, seek feasible ownership with a real beneficiary and manager alignment. Track the result through progress, delivery and truthful communication using public evidence. A substantive follow-up can protect work already done, repair a dependency or turn an outcome into usable organisational evidence; compare it with beginning another task. None of these stages is a hidden promotion score. Use actual current-run links and offered options, not remembered event titles or a mandatory project/report sequence.

A construction or learning choice can be worthwhile early enough to apply it, while the same displacement can be unaffordable just before a review. Explain the payback timing, accepted scope and treatment of existing commitments. Do not let broad company value substitute for an account of who receives what by when. Report genuine progress or results when offered and useful; do not repeatedly report an unfinished promise as a win.

## Respond to weak delivery without taking every task''')
for level in (1,2,3):
 p=dest/f'skills/decision/reference/roles/L{level}.md';s=p.read_text(encoding='utf-8')
 needle='## Reassess at the actual review'
 scope={1:'a guided but real deliverable and growing bounded ownership',2:'end-to-end module delivery, integration and accepted handoffs',3:'core-module decisions, coordination and verified technical outcomes'}[level]
 addition=f'''Treat {scope} as the current result. In the actual six-month window, seek the earliest supported ownership opportunity, advance it, resolve dependencies and use available manager communication to make truthful progress/results known. The published role is a baseline, not a ceiling on supported growth. Keep the current commitment's stage and next step; do not replace follow-through with another application or wait until the review has already happened to communicate. Judge timing and displaced commitments before a large optional task; do not infer that any fixed path guarantees advancement.

'''
 s=s.replace(needle,addition+needle,1);p.write_text(s,encoding='utf-8')
m=json.loads((dest/'manifest.json').read_text(encoding='utf-8'));m['name']='CareerSurvivor v30 candidate: Ownership, follow-through and review windows'
m['instruction']=m['instruction'].replace('Accepting extra responsibility is not completed work.',
'''Seek earliest sustainable promotion in each actual six-month window through feasible ownership, follow-through and manager-visible evidence. Track one live commitment from accepted responsibility to progress, delivery and truthful communication; compare closing or reporting real results with starting another project. Do not invent a linked outcome, hidden project score or mandatory choice sequence. Accepting extra responsibility is not completed work. Consider preventive risk attention at each allocation; retain unresolved warnings and match the response to the concern, without claiming a defuse receipt guarantees safety.''')
(dest/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for p in [dest/'README.md',*list((dest/'design').glob('*.md'))]:
 s=p.read_text(encoding='utf-8').replace('CareerSurvivor v28','CareerSurvivor v30 candidate').replace('v29 candidate execution contract','Execution contract inherited from v29')
 s+='''

## v30 candidate: linked ownership, review timing and prevention

The agent uses each actual six-month window to seek earliest sustainable advancement. One bounded primary commitment records its public-evidence stage, next step and acceptance condition; cooperation records manager/dependency alignment and real communication. Ownership, execution, delivery, reporting and acknowledgement are distinct. Offered follow-ups and truthful result reports are compared against new commitments. A completed useful result may merit recognition, while an uncompleted promise is not a win. No named story answers, unpublished thresholds or fixed project/report sequence are embedded.

Preventive attention is considered at each allocation from actual concerns and risk-adding choices. Specific escalating danger precedes optional growth. A maintenance receipt cannot prove clearance; different threats require matching responses. Public uncertainty prevents a guarantee of zero incidents, advancement or score. The plan schema and standard-library helpers are unchanged, with no additional compulsory helper call per story. Historical observation and offline checks do not validate this candidate's model behaviour or causal performance. Keep it separate from the active default until real execution acceptance is explicitly authorised and completed.
'''
 p.write_text(s,encoding='utf-8')
assert all(p.read_text(encoding='utf-8').isascii() for p in dest.rglob('*') if p.is_file())
assert {p.relative_to(dest/'skills').as_posix() for p in (dest/'skills').rglob('*') if p.is_file()}=={p.relative_to(source/'skills').as_posix() for p in (source/'skills').rglob('*') if p.is_file()}
for p in (dest/'skills').rglob('*.py'):assert p.read_bytes()==(source/'skills'/p.relative_to(dest/'skills')).read_bytes()
print(json.dumps({'candidate':str(dest),'skill_files':20,'python_helpers_unchanged':True,'new_model_calls':0}))
