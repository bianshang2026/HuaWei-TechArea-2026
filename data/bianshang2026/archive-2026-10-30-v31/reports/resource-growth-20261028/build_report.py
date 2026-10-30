"""Build a traceable resource guide from verified public-action statistics."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / 'resource_evidence.json').read_text(encoding='utf-8'))
raw = json.loads((HERE / 'public_actions.json').read_text(encoding='utf-8'))
CURRENT = 'engine=1.0.6;data=1.0.8'
labels = {'Prepare report materials': '准备报告材料', 'High-intensity work': '高强度工作', 'Skill learning': '技能学习',
          'Network maintenance': '关系维护', 'Health recovery': '健康恢复', 'Defuse legacy risk': '排雷',
          'Apply for a key project': '申请关键项目', 'Apply for rotation': '申请轮岗',
          'Build a mentorship': '建立导师关系', 'Report results to your manager': '向经理汇报成果',
          'Lay low and reduce risk': '低调降风险'}
fields = {'skill': '技能', 'network': '关系', 'output': '产出', 'health': '健康', 'dignity': '尊严', 'wealth': '财富'}


def table(headers, rows):
    return '\n'.join(['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join(['---'] * len(headers)) + ' |',
                      *['| ' + ' | '.join(str(v).replace('|', '/') for v in row) + ' |' for row in rows]])


energy_rows = []
for action, target in [('Prepare report materials', 'output'), ('High-intensity work', 'output'), ('Skill learning', 'skill'),
                       ('Network maintenance', 'network'), ('Health recovery', 'health')]:
    item = data['overview']['current_energy_actions'][action]
    stat = item['stats'][target]
    energy_rows.append([labels[action], fields[target], f"{item['n']}次/{item['sessions']}局", f"{stat['positive']}/{item['n']}",
                        stat['zero'], f"{stat['net_per_energy']:.3f}", f"{item['stats']['health']['mean']:+.2f}"])
energy_table = table(['投入', '所查目标', '样本', '目标增长次数', '零增长次数', '每点能量目标净增长', '平均健康变化/次'], energy_rows)
condition_rows = []
for row in data['condition_matrix']:
    if row['environment'] != CURRENT or row['target'] not in ('skill', 'network', 'output') or row['n'] < 2:
        continue
    stat = row['stats'][row['target']]
    condition_rows.append([row['level'], labels.get(row['action'], row['action']), fields[row['target']], row['starting_value'],
                           f"{row['n']}次/{row['sessions']}局", f"{stat['positive']}/{row['n']}", f"{stat['mean']:+.2f}"])
condition_table = table(['职级', '投入', '目标', '动作前目标值', '样本', '有增长', '平均净变化'], condition_rows)
main_rows = []
for row in data['action_matrix']:
    if row['environment'] != CURRENT or row['kind'] != 'main':
        continue
    main_rows.append([row['level'], labels.get(row['action'], row['action']), f"{row['n']}次/{row['sessions']}局",
                      *[f"{row['stats'][field]['mean']:+.2f}" for field in ('skill', 'network', 'output')]])
main_table = table(['职级', '主行动', '样本', '技能平均净变化', '关系平均净变化', '产出平均净变化'], main_rows)
sources_rows = []
for row in data['skill_sources']:
    if row['environment'] == CURRENT and row['level'] == 'L4':
        sources_rows.append([{'story': '剧情动作', 'energy': '能量动作', 'main': '主行动'}[row['kind']], row['n'], row['sessions'],
                             row['stats']['skill']['net'], row['cross_month_rows']])
sources_table = table(['来源', '动作片段', '会话', '技能净增长合计', '其中跨月片段'], sources_rows)
env_table = table(['原清单环境', '独立会话数'], [[key, count] for key, count in data['overview']['source_environments'].items()])
technical = [r for r in data['descriptive_story_types'] if r['level'] == 'L4']
story_table = table(['剧情标题描述分类', '片段数', '技能净变化', '关系净变化'],
    [[{'technical_learning_delivery': '技术/学习/知识传播等', 'other_story': '其他剧情'}[r['tag']], r['n'],
      r['stats']['skill']['net'], r['stats']['network']['net']] for r in technical])

text = f'''# 资源投入与成长机会：按当前环境、职级和实际反馈查询

日期：2026-10-28。目的：回答资源投到哪里出现过实际成长，而不是再用“哪个数字最小”决定所有投入。本报告不修改当前v17，也不触发API或游戏。

## 先给结论

1. **要补产出，先比较确实兑现的报告材料。** 当前环境44次报告有27次产出+1、17次+0。高强度11次有5次增长、6次+0，健康和尊严每次都-1。报告和高强度并非无条件替代，但两者都能完整兑现相同产出时，报告不承担高强度的已显示健康/尊严/风险成本。
2. **L4不应只刷产出。** 4个当前环境会话的L4同职级片段，剧情技能净+192、主行动净+24、能量净+5。剧情中的技术实践、能力应用、知识传播和合作机会值得认真处理；普通剧情后也有增长，不能说某个技术选项才有隐藏资格。
3. **产出或关系反复未兑现时，应比较别的成长维度。** 技能学习在当前10次样本中全部+1，耗2能量、健康-1。轮岗的当前样本太少，但L4唯一一次下一观察技能+2；项目21次均技能+1、10次没有产出增长。因此轮岗可列入比较，不能宣布它已被证明为最佳。
4. **关系维护要看当前实际反馈。** 32次样本17次关系+1、15次+0。不能因为Network数字比Skill小就重复维护；剧情合作和主行动也可能提供关系成长。导师在L1和L3表现不同，不能一概必选或禁选。
5. **健康和风险是持续参与的条件。** 健康维持足够工作余量，排雷按当前威胁响应。排雷的风险效应不在可见面板，不能以技能/产出+0认定它无效。现金还要覆盖已知义务，显示0变化不证明没有小数成本。

这已经能形成有反馈的条件式选择，但还不能声称存在所有状态通用的最优配方。

## 数据到底有多少

- 30个原始运行目录，按模拟器session合并为28个独立会话，4505次被接受且能配对下一份公开观察的动作。合并接续段、去除重复包装和失败调用；未配对的一次接受不算收益样本。
- GitHub整理版6局1057行动作，按整月轨迹定位到本机原始日志，再逐行按seq和7项变化核对：1057/1057一致。没有重复增加6个“新样本”。整理脚本没有成功回执过滤，但这6局没有发现动作条数或差值冲突，不能称原表数据错误。
- 当前环境engine1.0.6/data1.0.8只有5个会话、892次配对动作；其中677次同月同职级。它们来自不同策略，含一局混合接续，不是同策略5次受控重复。
- 当前5局能量预算独立核对为213点，逐动作能量差与公开cost一致。旧环境和缺失版本的记录单列，不混成当前收益率。

{env_table}

整理版A-risk-first等旧候选被仓库明确标注不符合26日新规则。其历史观察可以参考，推测门槛、固定日期配方和剧情答案不直接复制到新提交。[候选说明](https://github.com/bianshang2026/222/blob/main/candidates/Mikaela0127/README.md)。

## 1. 季度能量：已观察到的收益和代价

本表只含当前环境、同月同职级动作。每个目标分别统计，不把技能、关系和产出点直接相加。平均值受选项被选择时的状态影响，不能当随机试验的因果排名。

{energy_table}

高强度平均每次尊严-1，技能学习尊严未变。两次1能量报告若均兑现，可得到与一次2能量高强度相同的产出，同时避开其已显示副作用；但样本没有强迫同一状态同时选两种动作，不把总体0.614比0.364直接写成所有状态的保证。

排雷21次耗42能量，所有可见属性净变化为0。隐藏风险不能直接观察，因此本报告将其收益标为**不可由面板定量**，不是“0收益”。应根据后续公开警告、事故和恢复证据评估；不能把告警下降全部归于某一次排雷。

### 哪些状态下有增长，哪些没有

以下是历史样本的动作前数值，不是官方上限或新的固定门槛。只显示当前环境至少2次的目标条件；完整样本、同起点的其他属性和原始行号保留在resource_evidence.json。

{condition_table}

这些记录支持“相近条件下连续未兑现，应下调该目标收益预期并比较其他选择”，不支持“所有未来收益永久为0”。角色改变、目标下降或新的公开信息出现时要重新评估。比如L4产出26的报告零增长，与L5产出28的报告3/3均+1，是不同条件，不能跨职级继承旧判断。

## 2. 一个季度主行动名额投向哪里

主行动通常不耗Energy，但消耗每季唯一主行动名额，有实质机会成本。下表均是**下一份公开观察的净变化，主要跨月**，可能包含工资和结算，不当作纯动作因果收益。

{main_table}

可用判断：

- 项目有联合成长价值，但实际不总是三项一起涨。当前L4项目21次技能均+1，产出11次增长、10次为0；不能继续把三项纸面增量全记成确定价值，也不能把“申请被接受”当“已完成项目”。
- 轮岗在当前L2/L4/L5各仅1次，技能均净+2；L4关系/产出未增长。它适合列入能力目标的候选，样本不足以证明稳胜项目或隐藏晋升收益。
- 导师在当前L1的3次来自同一局，技能/关系均未增长；L3的3次关系净+5、技能净+1。不能全局宣布导师无效，也不能把某一局L1失败推广为所有职级规则。
- 经理汇报当前L1仅4次，多数可见目标未增长，不能当作万能晋升开关。真实合作、认可和交付需要结合原文反馈判断，面板没有公开的单独“领导好感”值。

## 3. 技能和关系的主要成长机会在剧情里

当前L4阶段，同职级片段的来源拆分如下。跨月片段单列，因此表里是观察到的净增长归属，不是对动作的随机因果估计。

{sources_table}

剧情占这三类L4技能净增量的192/221，约86.9%。这说明季度预算不应承担所有成长任务。每月剧情中的技术实践、学习应用、知识传播、合作与责任范围变化都要纳入长期计划，季度预算则用于补实际缺口和保护持续参与。

按剧情标题作描述性分组（仅供分析，不放进提交的答题映射）：

{story_table}

其他剧情也有技能增长，故不能把所有剧情增量都解释为选了某类技术答案。没有未选选项的同条件结果，无法声称某个故事选项永远最优。看起来“有高级职责”也不证明具有隐藏晋升资格。

### 为什么L4的能力成长值得提高优先级

| 当前环境局 | 未晋升时的公开评审观察 | 后来首次观察到升L5 |
| --- | --- | --- |
| v14，73.07 | 第36月Skill84/Network36/Output25，A | 第42月Skill105/Network34/Output26，L5 |
| v17，60.68 | 第42月Skill77/Network35/Output24，A | 第48月Skill100/Network34/Output26，L5 |

这些状态是评审时首次公开观察，升职摩擦可能已结算，不是精确门槛输入。它们支持重新审视“Skill数字大，所以已经足够”的假设，不能据两局推导固定技能阈值。当前规则不能把外部6局拟合的隐藏门槛当官方规则使用。

## 4. 可执行的资源选择顺序

1. 先明确当前目标：根据经理原文和实际问题，选交付、能力、合作或具体风险，不按原始数字最小排序。低绩效本身也是就业威胁。
2. 分别列出Energy、主行动名额、健康/现金余量和剧情机会。主行动0 Energy不是没成本，剧情也会消耗身体、时间、现金或合作空间。
3. 查询同环境、同职级、尽量相近起点的目标反馈，同时看健康/尊严等代价；查不到是未知，不补成0。总体平均只能辅助。
4. 在当下可行的选项中比较当前目标和机会成本。报告兑现且不需要承担额外副作用时优先考虑；反复不兑现则比较能力成长、合作、恢复真实损失或解决风险。不是自动轮换或全部转技能。
5. 接受后观察一次，记录目标实际增量和其他变化；跨月/升职时标明混杂。后续决策使用最新记录，不继续引用旧收益为“可靠”。
6. 正式评审出现在入第6/12/18等月的观察中，往往先于该月季度行动。按实际阶段判断；第3/9/15等季度及随后剧情的准备影响下一窗口，第6月行动不能倒补已经结算的第6月评审。末次评审后的增长只影响终局相关属性，不倒算为推动已发生的晋升。

示例：当下某目标已在相近条件连续未增长，不能因“纸面加得最多”继续投入；若有可行能力目标，比较当前公开的技能学习/轮岗/技术实践。当前数据能提供学习+1与健康-1的10次反馈，轮岗仅少量净+2反馈，需区别证据数量。这个示例不规定L4一律轮岗或固定学习加恢复配方。

## 5. 整理版里的新候选也提供了反例

仓库v3在同engine/data下尝试“默认学习、未涨记为封顶”，两局65.34/L5、55.48/L4；v4尝试按本职级最高值恢复，61.99和65.55，均48月才L5，均被作者否决。不能看到当前学习10/10+1，就把所有资源机械改为学习。[v3记录](https://github.com/bianshang2026/222/blob/main/candidates/Mikaela0127/career-survival-v3/TESTS.md)、[v4记录](https://github.com/bianshang2026/222/blob/main/candidates/Mikaela0127/career-survival-v4/TESTS.md)。

仓库official/TESTS.md还报告同engine/data的6局53.73—71.96、均值64.97，无淘汰，均L4/L5；其中前两局与后四局Skill存在小修改，模型接口也与本地不完全相同。后四局据作者记载使用完全相同ZIP，其均值为63.38，不能把6局总均值当同一字节版本的成绩。它们没有原始动作日志，作为**摘要证据**单列，不加入4505次动作或当前收益率。两局三次早C都最终L4，再次提示早期准备的重要性，但不是确定因果。[测试摘要](https://github.com/bianshang2026/222/blob/main/official/TESTS.md)。

77.21分L6仍只有摘要、没有原始日志。不能用一个未还原的高分例子证明新分配最优，也不能将旧1.0.5的L6节奏当作当前环境必可复制。

## 6. 文件、复算与后续记录

- resource_evidence.json：按环境/职级/动作/起点的独立目标统计、样本数、多个目标向量和来源示例。
- public_actions.json：4505次原始接受动作的配对观察、成本、差值、来源行号，保留跨月/职级标签和每条原文件hash。
- validation.json：1057行独立核对、当前213点能量预算复核、33份原事件文件hash不变，不是Agent遵循或策略实战测试。
- query_growth.py：离线查询，传入职级、目标及可选起点，返回反馈、样本数和代价。没有匹配样本明确返回no_matching_sample，不返回0收益或派发行动。
- references/：GitHub原文/CSV快照，Git blob SHA核验通过。其推测和指令都是参考材料，不执行第三方脚本或改变本项目约束。

后续每局追加同样的“环境/角色/起点/目标/实际结果/代价/评审时点”记录，重新汇总即可；当前策略仍v17，本次未自动改策略、回滚、推送GitHub或调用模型。只有另获授权的模型评测才能验证新的分配是否提高生存和职级。
'''
(HERE / '资源投入与成长机会.md').write_text(text, encoding='utf-8')
print(json.dumps({'report': '资源投入与成长机会.md', 'characters': len(text), 'tables': 6, 'model_calls': 0}, ensure_ascii=False))
