from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import gzip
import json

stage = Path(__file__).resolve().parent
data = json.loads((stage / 'all_public_run_audit.json').read_text(encoding='utf-8'))
summary = json.loads((stage / 'comparison_summary.json').read_text(encoding='utf-8'))
latest = next(r for r in data['runs'] if r['id'].endswith('/24abe4d3'))
assert len(data['runs']) == 19 and len(data['interrupted']) == 1
assert Counter(r['origin'] for r in data['runs']) == {'local':10,'collaborator':9}
assert all(r['report_matches_public_ending'] for r in data['runs'])
sessions = [json.loads((Path(r['path'])/'score_report.json').read_text(encoding='utf-8'))['session_id'] for r in data['runs']]
assert len(set(sessions)) == 19
assert all(p['month'] % 6 == 0 and int(p['to'][1:])-int(p['from'][1:]) == 1 for r in data['runs'] for p in r['promotions'])
assert len(summary['level4_reviews']) == 43 and sum(r['promoted'] for r in summary['level4_reviews']) == 11
assert len(summary['level5_reviews']) == 9 and sum(r['promoted'] for r in summary['level5_reviews']) == 1
assert Counter(w['months'] for w in summary['level4_waits']) == {18:10,24:1}
assert summary['latest']['energy_spent'] == 48
assert len(latest['plateau_actions']) == 6
assert latest['score']['quantitative_score'] == 63.27

index = []
for r in data['runs']:
    index.append({k:r[k] for k in ('origin','id','path','model','version','source_sha256','promotions','score','quarter_counts')})
(stage / 'run_index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
with gzip.open(stage / 'all_public_run_audit.json.gz','wt',encoding='utf-8') as f:
    json.dump(data,f,ensure_ascii=False)

lines = ['# 19局公开数据联合分析：晋升瓶颈到底在哪里', '',
         '分析日期：2026-10-21。只读取本机和用户提供的协作者运行记录；未访问隐藏模拟器数据，未调用模型，未修改当前策略。', '',
         '## 结论', '',
         '这次v7确实没有解决晋升效率：63.27/B、48月存活，12/18/30/48月分别升到L2/L3/L4/L5。主要不是在L5反复失败，而是48月才到L5，已经没有下一次半年评审。', '',
         '数据支持的瓶颈是：早期评审掉队形成后续时间损失；L4时产出/关系进入反复可见平台，技能成长与其余条件的联合准备不足；模型继续按原始数字大小认定产出唯一短板、依赖剧情措辞和假设，没有把动态决策要求可靠执行。不能把问题简化为“只补技能”或“少保健康”。', '',
         '我此前把增加动态决策说明当作足够的政策改进，却没有先用全部历史样本校验平台与评审准备情况。这一改法缺少行为层面的验证；118项静态通过不证明策略能提分。', '',
         '## 数据范围与核验', '',
         '- 共19个不同session的有终局记录：本机10局、协作者9局；另1局PermissionError中断单列。19份score_report均与各自公开observe终局完全一致。',
         '- 只对成功接受的动作计收益；按tool_call_id去除封装重复。相同月份且职级未变的变化用于局部收益；跨月变化不当单动作因果。',
         '- 下表“评审前S/N/O”是结算前最后一次动作的输入快照，不是内部评审器精确输入；该动作及被动事件可能先改变数值。公开阈值推断必须保留这一误差。',
         '- 模型别名、环境版本、随机剧情不完全受控；跨局差异是关联证据，不能冒认同条件因果实验。旧局缺快照时不补造策略版本。', '',
         '## 最新v7与对照的晋升时间', '',
         '| 运行 | 得分 | L2 | L3 | L4 | L5 | L6 |', '| --- | ---: | ---: | ---: | ---: | ---: | ---: |',
         '| 最新v7 | 63.27 | 12 | 18 | 30 | 48 | — |',
         '| 本机v2 | 70.67 | 6 | 12 | 24 | 42 | — |',
         '| 本机v3 | 69.78 | 6 | 12 | 18 | 42 | — |',
         '| 协作者A高分局 | 72.46 | 6 | 12 | 18 | 36 | 48 |', '',
         '最新v7到L4比A高分局晚12月。两局从L4到L5都用了18月；所以本次差距不能全归因于L4阶段行动太慢。已晋升L5的11局中，10局L4停留18月，1局24月。没有样本证明12月内可从L4晋升，不能把18月断言为官方最低任期，也不能保证改一次策略就缩短。', '',
         '## 本局两个早期窗口为什么没过', '',
         '第6月前公开快照S9/N1/O3：第5月公开替实习生说明署名贡献后，关系从3降到1；之后升职未发生。A局先走私下纠正路线，仍有关系损失，但评审前关系恢复到3并于6月晋升。当前数据说明评审前关系损失具有实际代价；并不证明公开维护署名总是错误，或私下处理一定能升职。', '',
         '第24月前S38/N12/O13未晋升，第30月前S42/N21/O16才晋升。20/21月的安全举报、代码阻断及后续说明等动作有实际关系损失；22月回滚、就医、停止加班等也损失产出。这些动作有合理安全/健康理由，不能全部反向标成错误，但它们解释了为什么仅用“关键项目同时加三项”的纸面收益不足以预测评审准备程度。需要及时识别和修复实际损失。', '',
         '## L4瓶颈：联合准备，不能靠原始数字比大小', '',
         '共43次L4评审，其中11次晋升、32次未晋升。11个成功样本的结算前Skill为92–107；这是样本区间，不是官方门槛。关系/产出接近平台时，较低Skill的多个样本仍未升：', '',
         '| 运行与月份 | Skill | Network | Output | 结果 |', '| --- | ---: | ---: | ---: | --- |',
         '| 本机v2，36月 | 85 | 36 | 26 | 未升 |',
         '| 本机v2，42月 | 100 | 36 | 26 | 升L5 |',
         '| 最新v7，42月 | 74 | 36 | 26 | 未升 |',
         '| 最新v7，48月 | 94 | 36 | 25 | 升L5 |',
         '| A高分局，30月 | 82 | 36 | 26 | 未升 |',
         '| A高分局，36月 | 99 | 36 | 26 | 升L5 |',
         '| 协作者MergedV2，48月 | 105 | 33 | 19 | 未升 |', '',
         '这组证据强烈反驳“Output数字小，所以继续刷Output才会升职”。它也反驳Skill达到某个数便充分晋升。技能、关系、产出与任职时间同时变化，无法仅凭这些样本识别唯一公式或排除任期等因素。对于最新42月的状态，Skill成长不足是优先检查的候选；不是让所有阶段改为盲刷Skill。', '',
         '## 行动收益出现了可重复的平台', '',
         '以下只计同月、同职级、动作成功后的零目标增量。它们是当前本地数据的强经验规律，不宣称云端永远采用相同封顶规则。', '',
         '| 职级 | 报告动作产出零增长处 / 次数 / 涉及局数 | 关系维护零增长处 / 次数 / 涉及局数 |',
         '| --- | --- | --- |',
         '| L1 | Output3 / 14次 / 11局 | Network3 / 14次 / 9局 |',
         '| L2 | Output6 / 13次 / 11局 | Network7 / 8次 / 6局 |',
         '| L3 | Output16 / 12次 / 9局 | Network21 / 3次 / 3局 |',
         '| L4 | Output26 / 25次 / 11局 | Network36 / 14次 / 8局 |',
         '| L5 | Output38 / 2次 / 2局 | Network54 / 1次 / 1局 |', '',
         '因此应区分增长、维护和条件变化：跌出平台后的恢复可有价值，到平台后重复尝试的增长预期应降低；升职后不能照搬旧平台。最新48月已升L5，模型仍以“Output在26封顶”解释主行动；这是旧职级判断未重置的例子。但该时点已经没有后续评审，不能把它说成此前晋升失败的原因。', '',
         '## v7的“动态”没有落实在哪里', '',
         '- 30月动作说明明确称“Output15远低于Skill45和Network20，是清楚的晋升瓶颈”；36月、39月继续类似比较。当前Skill明确反对这种不同量纲比大小，但模型实际执行仍违背。',
         '- 41月剧情说技术多年第一、晋升慢，模型据此选更多非正式社交；本步公开结果Health−2、Network无增长。它把剧情叙述当成面板瓶颈证据，未证明Skill74已足够。不能据此反推另一选项一定能挽救42月评审。',
         '- 48月声称“只有Network还会动”，但当前选项中仍有Skill learning（明示Skill+1、Health−1、耗2Energy）；模型没有测试它。未选择分支的实际收益仍未知，不能直接补造Skill增量。',
         '- 本局203次接受动作、无工具名错配，版本摘要与v7一致；主要证据指向决策及状态估计，不能用“后台没更新”解释。', '',
         '## 资源与分数：恢复偏多，但不是唯一原因', '',
         '| Energy用途 | 最新v7 | 本机v2 | A高分局 |', '| --- | ---: | ---: | ---: |',
         '| 报告 | 18 | 23 | 26 |',
         '| 关系维护 | 10 | 1 | 6 |',
         '| 健康恢复 | 8 | 4 | 4 |',
         '| 排雷 | 12 | 20 | 6 |',
         '| 高强度 | 0 | 0 | 6 |',
         '| 合计 | 48 | 48 | 48 |', '',
         'v7健康恢复8次，其中45月前4次发生于Health≥7（6/15/33/42月），需要逐项结合威胁审查；不把全部算浪费。本机v2排雷20Energy仍70.67，说明“整体防守太多”不是足够解释。三局Skill learning都为0次，所以也不能仅靠这个次数解释分差。Skill learning公开每2Energy只明示+1Skill，单纯多学几次不太可能抹平所有早期时间损失。', '',
         '最新v7比v2少7.40分：按报告中已四舍五入的维度，财富约−2.40、技能−2.75、关系−2.00、风险−1.00，健康尊严约+0.75。职级终局同为L5，但较晚晋升损失了高一级工资的兑现时间；同时技能和关系终局也较低。这不是只要再加一次晋升就能解释完的差距。', '',
         '## 真正的L5→L6证据很少', '',
         '只有9次L5评审，8次未升、1次升L6。唯一成功局第36月就到L5，第48月前快照S131/N54/O38；其他失败快照包括S124/N51/O38、S124/N52/O34等。可推断需要更早进入L5并继续联合积累，但不能据此写死“Skill131必升”。最新v7没有任何一次以L5身份参加后续评审。', '',
         '所有已观察晋升都发生于半年窗口、每次只升一级。若未来也只有这条通道，从L1经历8个窗口最多到L9；L10是否存在额外/越级机制，在现有公开数据中没有验证。不能把L10当成已证明可达。', '',
         '## 下一步应该验证什么', '',
         '1. 先用已观察成功轨迹检验早期评审的准备与损失保护：6/12/18月连续晋升是否可重复，而非把所有资源压在L4末期补救。月份是评估目标，不是保证或新的固定动作套餐。',
         '2. 在模型能用的短状态中记录当前职级、平台证据、已实现净变化和评审准备。让“只有某项不足”等结论给出可核查依据；与公开结果冲突时重新比较。不再只追加一句“请动态决策”。',
         '3. 区分季度+1的小幅投入与剧情/主行动的联合成长，主动审查关系/产出损失能否在评审前修复。严重危机仍需即时响应，避免为试探晋升赌淘汰。',
         '4. 当前没有证据证明任何候选能稳定超过L6。后续经授权的受控实跑记录模型/环境/策略摘要，同时看存活、晋升时间、分数及实际是否遵循；不以静态测试替代策略有效性验证。', '',
         '本次仅分析并保存报告，不更改正式Skill、不启动付费游戏。', '',
         '## 全部19局索引', '',
         '| 来源/运行 | 分数 | 存活月 | 终局级别 | 晋升月 |', '| --- | ---: | ---: | --- | --- |']
for r in data['runs']:
    lines.append('| '+('本机' if r['origin']=='local' else '协作者')+' '+r['id']+' | '+str(r['score']['quantitative_score'])+' | '+str(r['score']['survival_months'])+' | '+str(r['final_attributes']['level'])+' | '+', '.join(str(p['month']) for p in r['promotions'])+' |')
lines += ['', '## 可复核文件', '',
          '- run_index.json：每局路径、模型名、策略快照名、原始事件SHA256和成绩。',
          '- comparison_summary.json：评审比较、实际Energy分配、L4等待时长。',
          '- all_public_run_audit.json.gz：19局完整派生公开观察和已接受动作，解压后为JSON；原始日志保持原处。',
          '- analyze.py / summarize.py / detail_findings.py / public_log_parser_source.py：只读重建脚本。',
          '- validation.json：本次事实核验清单；没有行为效果/付费实跑测试。', '']
(stage / '晋升瓶颈联合分析.md').write_text('\n'.join(lines),encoding='utf-8')
validation = {'time_utc':datetime.now(timezone.utc).isoformat(),'terminal_records':19,'unique_sessions':19,
              'local':10,'collaborator':9,'interrupted_separate':1,'public_ending_equals_report':19,
              'L4_reviews':43,'L4_promotions':11,'L5_reviews':9,'L5_promotions':1,
              'L4_promoted_waits':{'18_months':10,'24_months':1},
              'model_calls':0,'policy_modified':False,'score_or_private_formula_inferred':False}
(stage / 'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(validation))
