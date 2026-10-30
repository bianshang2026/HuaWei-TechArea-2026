from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,shutil,ast,re
ROOT=Path(r'<PROJECT>');HERE=Path(__file__).parent
runs=json.loads((HERE/'public-runs.json').read_text(encoding='utf-8'))
cmp=json.loads((HERE/'comparison.json').read_text(encoding='utf-8'))
v=next(r for r in runs if Path(r['run']).name=='15655b33')
assert all(hashlib.sha256((Path(r['run'])/name).read_bytes()).hexdigest()==h for r in runs for name,h in r['hashes'].items())
current={x['session']:x for x in cmp['index'] if x['current']}
assert len(current)==17
promoted=[x for x in current.values() if x['stats']['level']=='L2']
assert len(promoted)==7
assert all(re.search(r'bonus\s*\(C\)',x['text']) for x in current.values())
acts={a['line']:a for a in v['actions']}
assert v['first_review']['line']==101 and acts[98]['month']==5
assert acts[98]['selected']['choice']==1
assert acts[98]['stats_before']['output']==3 and v['first_review']['stats']['output']==1
assert acts[120]['line']>101 and acts[124]['line']>101
assert [(a['line'],a['selected']['action']) for a in v['actions'] if a['line'] in (60,64,68,74)]
rd=Path(v['run']);handbook=None
for p in rd.glob('events-*.jsonl'):
 for l in p.read_text(encoding='utf-8').splitlines():
  r=json.loads(l);node=r.get('payload') or {}
  if r.get('kind')=='tool_result' and node.get('tool_name','').endswith('show_employee_handbook'):
   raw=node.get('raw_output') or {};raw=raw.get('result') if isinstance(raw,dict) else None
   if isinstance(raw,str):handbook=raw
assert handbook and 'exact thresholds are hidden' in handbook
out=ROOT/'docs/early-promotion-review-20261030';out.mkdir()
(out/'public-handbook-from-v29.md').write_text(handbook,encoding='utf-8')
(out/'first-review-comparison.json').write_text(json.dumps({'scope':'34 local run directories, 18 current-environment first-review segments, 17 unique simulator sessions; observational data, not controlled causal tests','first_reviews':list(current.values()),'promoted_count':len(promoted),'v29':v,'source_hashes_verified':True},ensure_ascii=False,indent=2),encoding='utf-8')
for name in ['details.py','compare.py','save_report.py']:shutil.copy2(HERE/name,out/name)
shutil.copy2(HERE.parent/'early_promotion_review_20261030.py',out/'collect_public_logs.py')
report='''# 第6月未升L2：v29具体选择与早期窗口复盘

2026-10-30。只读取公开MCP运行日志与公开手册；没有运行模拟器、调用模型、查询余额或修改当前策略。默认v28及v29候选保持。目标应是尽早拿下前三次晋升窗口：6月L2、12月L3、18月L4；这是策略目标，不是官方保证。

## 结论

本次主要缺口是临近评审的机会成本判断和收益验收，不是工具调用数量不足。v29把读取/观察/计划/资源与评审检查的最低执行链补齐，但这些工具没有验证模型关于“这项工作更值得做”“收益已获得”“来得及补救”的语义判断。FT:checked只是模型写下的标签。

最强的可见证据是：第5月完整CI建设明确会延后两个既定项目，模型知道这个成本仍选它。随后第一次观察已经进入6月并结算评审，产出3→1、关系3→2，技能9→9，评级C、仍L1。第6月后续的关系/产出修复和季度项目不能追溯改变已完成的评审。相邻观察跨月及评审结算，无法隔离每项变化的单一因果；不能声称另一选项一定晋升。

## 逐项核对（v29原始events行号）

| 时点 / 行 | 实际选择 | 后续可见结果 | 判断问题 |
| --- | --- | --- | --- |
| 第2月，36 | 用提问引导新同事发现设计问题 | 同月：技能6→7，产出3→2，关系3→3 | 是培养与交付的取舍，不能写成二者同时获益。后来产出恢复，故不是本局未晋升的唯一解释；直接指出必须修复也应认真比较，不能等同不尊重新人。 |
| 第3月，60 | 关系维护 | 同月：能量3→2，关系3→3 | 已付出能量但没有观察到关系增加；不能把菜单+1当到账。不能据此宣布固定关系上限。 |
| 第3月，64 | 准备报告材料 | 同月：能量2→1，产出3→3 | 没有观察到产出增量；仍以此作为评审积累，证据不足。 |
| 第3月，68 | 健康恢复 | 同月：健康5→7，耗1能量 | 有实际恢复，不可一概称浪费；但不能用它证明交付改善。 |
| 第3月，74 | 申请关键项目 | 下一观察跨至4月，技能9、关系3、产出3均不变 | 机会参与不等于成果兑现；此时应标记增长未知/未观察到，而不是宣称三项收益已拿到。 |
| 第5月，94 | 客户来访选择工作午餐+演示 | 同月：健康6→7，尊严10→9，关系/产出均不变 | 模型称晚餐仅“边际关系收益”，但没有比较数据支持。没有反事实证据把午餐定为必错；只能指出其收益判断过于肯定。 |
| 第5月，98；评审101 | 花两周建设完整CI；已知两个项目会延期 | 进入6月首次观察：技能9不变、产出3→1、关系3→2；C且未升 | 临近本窗口，把确定的延期成本换成未经确认能在评审前兑现的长周期收益，是本局最关键的可疑选择。 |
| 评审后，102/104/106 | 运行评审检查、修改计划、放宽CI门槛 | 检查成功返回，后续产出与关系有所恢复 | 有纠偏执行，但这次评审已经结束。不能将“下次检查再纠偏”代替当下决策前的保护。 |
| 评审后，120/124/后续主行动 | 高强工作+关系维护+关键项目 | 最后第7月仍L1 | 用于之后窗口，不是第6月晋升准备。 |

## 对照已有早升局

按run_manifest只取engine1.0.6/data1.0.8，当前本地有18个包含首评的运行段、17个独立模拟器session，其中7个首评观察到L2、10个仍L1。这17局首评都是C。这个样本足以否定“C就必定不能晋升”，不能据它计算稳定胜率、推断晋升公式或制定数字门槛。已复核34个本地运行目录；不将旧版本、重复接续或GitHub整理副本当额外当前样本。

同版本v24（c5c73776）实际在6/12/18月达到L2/L3/L4，首评C；v26（6c620541）6月C亦升L2，12月仍L2、18月L3。因此前三次窗口连续晋升已有实例，但换策略或换事件不能保证复现。

v24第5月后段保持真实交付并有合作；v26第5月先修复边界沟通造成的关系损失，再处理范围评估、选择分阶段重构，首评时已升L2。它们遇到的故事不同，不能把最后一项动作称为晋升按钮，也不能直接把其选项写成答案表。

v29与早升局共同有项目申请；不同的是临评前的交付/合作轨迹。继续强调“总接关键项目”或“一味增加产出动作”不能解决实际收益未兑现和最后时点的损失。

## 下一版应强化的决策约束

1. 在当前运行中识别最近的实际评审时点与可用机会，临近窗口优先保住已承诺交付和必要合作。新的可选大任务若明确挤掉现有项目，必须说明受益是否能在本次评审前兑现、被挤掉的责任如何处理、延后方案与机会成本；不能只凭“为公司创造价值”通过。
2. 对每次动作区分菜单承诺、模型预期、回执成功、真实新状态、后续成果。即时收益未出现时修改预期；相邻动作的因果不确定时保留未知，不以潜在固定上限解释并硬编码。
3. 先比较最强可行备选，再决定。不要把“直接标must-fix”自动写成伤害新人，不要把长周期基础设施改善自动写成紧急且划算。
4. 1—3级的发展目标要同时覆盖可交付成果、实际能力和必要合作；临评前主动检查哪一项正在受损。有条件的成长投入可以提早做，已到窗口边缘则不能默认还有一整个季度回血。
5. 健康/尊严和具体风险保持可继续工作的余量，按真实威胁应对；不追求无条件满值，也不为赶晋升越过公开风险义务。禁止将历史面板值写成官方门槛或事件选择答案。

这些是下一次候选应接受的选择质量验收标准。当前未部署新策略、未运行额外付费测试，不把分析建议标为已验证提升。

## 为什么不能保证100%

本局公开手册明确说晋升依赖Skill、Network、Output和level，具体阈值不公开，并且信息不完备。官方提交规则禁止把未公开阈值、公式或记忆事件答案硬编码到提交。现有不同事件和不同起点不是受控试验，无法证明某个可见数字或固定路径一定晋升。能够承诺的是按当前证据严格检查成本、实际收益和窗口；不能承诺官方隐藏评审结果。

## 核查与保存

- 原始局：.career_sim_runner/career_emu/outputs/CareerSurvivor/20261030T023025Z/15655b33。
- first-review-comparison.json：当前环境17个独立session首评、本局完整公开轨迹与来源哈希。
- public-handbook-from-v29.md：本局show_employee_handbook原始公开内容。
- 同版本、当前状态、菜单和起点未全部受控；本报告没有生成“另选一次”的模拟结果。
- 所读原始events文件的SHA256分析后复核一致；只新增派生报告和改进日志。
'''
(out/'第6月未升L2与前三次窗口选择复盘.md').write_text(report,encoding='utf-8')
log=ROOT/'docs/IMPROVEMENT_LOG.md';backup=out/'IMPROVEMENT_LOG.before.md';shutil.copy2(log,backup)
with log.open('a',encoding='utf-8') as f:f.write('\n\n## 2026-10-30：v29首评具体选择与前三次晋升窗口复盘\n\n只读核对34个本地公开运行目录，当前engine1.0.6/data1.0.8首评18段/17独立session，7局L2、10局仍L1，均C，不推定门槛/胜率。v29第5月98行完整CI明示两个项目延期，101行观察已到6月并C/L1，产出3→1、关系3→2；6月季度行动在评审之后。另核对同月代码评审取舍、资源收益未兑现及模型过度确定的说明；对照v24的6/12/18月连续晋升，不补造反事实。报告docs/early-promotion-review-20261030/第6月未升L2与前三次窗口选择复盘.md；原始events哈希一致，未改solution/候选/运行器、未调用模型/模拟器/余额，未上传。下一候选应强化临评承诺与机会成本、实际收益核验；未宣称百分百晋升。\n')
print(json.dumps({'report':str(out/'第6月未升L2与前三次窗口选择复盘.md'),'public_logs_unchanged':True,'new_model_calls':0,'strategy_changes':0,'current_first_review_sessions':len(current),'first_review_promotions':len(promoted)},ensure_ascii=False))
