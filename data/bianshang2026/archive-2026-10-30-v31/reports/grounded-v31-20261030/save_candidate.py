from pathlib import Path
from datetime import datetime,timezone
import json,shutil,sys,hashlib
ROOT=Path(r'<PROJECT>');HERE=Path(__file__).parent;sys.path.insert(0,str(ROOT))
from career_sim_runner.harness import strategy_digest
src=HERE/'candidate';dest=ROOT/'strategy_candidates/v31-grounded-ownership-20261030';out=ROOT/'docs/grounded-v31-20261030'
assert not dest.exists() and not out.exists()
v=json.loads((HERE/'validation.json').read_text(encoding='utf-8'));r=json.loads((HERE/'public-replay.json').read_text(encoding='utf-8'))
assert v['existing_functional_checks']['exit_code']==0 and '71 passed' in v['existing_functional_checks']['output']
assert v['pinned_official_local_structure']['exit_code']==0 and len(r['cases'])==6
before_digest=strategy_digest(ROOT/'solution')
backup=ROOT/'.career_sim_runner/change_backups'/('grounded-v31-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'));backup.mkdir()
shutil.copy2(ROOT/'docs/IMPROVEMENT_LOG.md',backup/'IMPROVEMENT_LOG.before.md')
shutil.copytree(ROOT/'solution',backup/'solution-before',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
shutil.copytree(src,dest);out.mkdir()
for name in ['validation.json','public-replay.json','verify_candidate.py','replay.py','save_candidate.py']:shutil.copy2(HERE/name,out/name)
shutil.copy2(HERE.parent/'v31_grounded_20261030_prepare.py',out/'prepare.py')
status={'status':'candidate_saved_not_loaded','candidate':str(dest),'candidate_digest':strategy_digest(dest),'previous_default_digest':before_digest,'related_offline_tests':71,'public_replay_cases':6,'candidate_real_execution':'not_tested','candidate_promotion_effect':'not_tested','new_model_calls':0,'new_simulator_actions':0,'backup':str(backup),'official_final_pending':['presentation.mp4']}
(out/'candidate-status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2),encoding='utf-8')
text='''# v31：证据判断、沟通方式与重要项目主动性

2026-10-30。按用户要求修改：减少无依据猜测、为人圆融、重要项目尽量承接。依据v30真实局41d82845的具体失误及已保存公开记录，无新模型/模拟器动作。

## 本次修改

1. 区分已观察事实、菜单预期和未知。新状态与预期矛盾时撤回该收益判断，不再用“可能延后结算”、隐藏上限、经理动机或某数值足够来填补证据缺口。影响下一次资源投入的差异，使用既有compact辅助代码核对原始before/after、动作和真实回执；拿不到证据就标未知并比较备选，不补造通过。
2. 沟通分别比较事实内容、对象、渠道、时机与后续落实。认真比较真实且及时的私下对齐、书面澄清或公开纠正，确保相关人在作重大决定前获知真实信息；减少无必要的公开对立。不能将书面沟通自动等同隐瞒，也不能为圆滑默认虚假承诺或编造菜单里没有的折中项。
3. 更主动争取有业务价值、支持和可执行交付路径的重要项目。低职级、可选事项或一般努力成本本身不再构成退避理由。具体容量冲突与紧迫风险仍要解决，优先比较菜单提供的支持/范围/优先级安排。承接后更新一项主要承诺的阶段、下一步、交付和经理沟通，不反复申请代替成果。
4. 经理汇报的协调与认可价值单独判断，不因尊严满值就判为浪费。真实进展、已交付和已认可分开记录。
5. 健康恢复与组织/隐藏风险响应分开，不把HR风险提示解释成恢复健康便已处理。Energy检查不覆盖先前主行动快照，纠正上一局的同月比较问题。

保留每动作一次当前菜单、启动Skill读取、原生计划和季度/评审检查。仍是两Skill，20个Skill文件，没有改官方loop、MCP或评分；Python辅助代码保持不变。仅在影响后续判断的重大差异时要求已有检查，不给每个普通剧情新增一次脚本或模型调用。

## 验证

- 隔离候选副本71项现有相关功能检查通过，官方本地结构通过，英语ASCII/文件布局通过。
- 6组v30公开原始动作的compact回放通过；其中3组明确报告目标收益shortfall，Health恢复实际+2被正确识别，跨月比较保留因果限制。输入未被修改，未执行模拟器动作。
- 正式最终验证仍缺presentation.mp4。
- 回放证明辅助计算能识别差异，不证明模型会调用、理解或遵守。新v31没有实际模型执行、晋升或费用验证，不承诺零幻觉、绝无事故、必升L2或分数提升。

## 加载与备份

按本次策略修改要求，候选检查后准备原地加载为新局默认，单独保存activation记录；备份原solution及官方已安装文件，保留密钥、历史会话和日志，不清空工作区。加载状态以../v31-activation-20261030/activation.json为准，候选保存本身不代表已加载。未新增付费实跑或上传。
'''
(out/'v31修改与无API验证.md').write_text(text,encoding='utf-8')
with (ROOT/'docs/IMPROVEMENT_LOG.md').open('a',encoding='utf-8') as f:f.write('\n\n## 2026-10-30：v31证据/圆融沟通/重要项目主动性\n\n按用户要求对v30具体失误修订两Skill、共享参考、十级责任指导及manifest/design：事实/预期/未知区分，重大矛盾调用已有compact或显式未知；按对象渠道时机比较真实沟通，避免把书面澄清自动判隐瞒；重要项目在价值与支持可执行时偏向承接并跟进交付/经理沟通，维持紧迫风险与容量边界；经理汇报不因尊严满被贬低；组织风险不等同健康恢复。Python辅助代码/官方loop/MCP/评分未改，71项相关无API检查及官方本地结构通过，6组实际公开输入回放通过/3组shortfall；正式仍缺视频。v31真实执行与晋升待验收，无新模型或动作。报告docs/grounded-v31-20261030/v31修改与无API验证.md，备份'+str(backup)+'。\n')
assert strategy_digest(ROOT/'solution')==before_digest
print(json.dumps({'candidate':str(dest),'digest':status['candidate_digest'],'checks':71,'replay_cases':6,'model_calls':0},ensure_ascii=False))
