from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime,timezone
import json,hashlib,shutil
HERE=Path(__file__).resolve().parent;ROOT=Path(r'<PROJECT>')
windows=json.loads((HERE/'windows.json').read_text(encoding='utf-8'));runs=json.loads((HERE/'run-index.json').read_text(encoding='utf-8'));stats=json.loads((HERE/'summary.json').read_text(encoding='utf-8'));hashes=json.loads((HERE/'source-hashes.json').read_text(encoding='utf-8'))
valid=[w for w in windows if w['status']=='observed_review'];cur=[w for w in valid if w['environment']=='engine=1.0.6;data=1.0.8']
# Independent boundary checks: every paired choice precedes its target review;
# a choice after a previous review never leaks back into that settled window.
sources={p:{i:json.loads(l) for i,l in enumerate(Path(p).read_text(encoding='utf-8-sig').splitlines(),1)} for p in hashes}
def time(s):return datetime.fromisoformat(sources[s['file']][s['line']]['ts'].replace('Z','+00:00'))
assigned=set();boundary_count=0
for w in valid:
    boundary=time(w['review_observation']['source'])
    for a in w['actions']:
        key=(w['session_id'],a['call_id']);assert key not in assigned;assigned.add(key)
        assert time(a['source'])<boundary
        assert a['month']<=w['review_month']
        if time(a['after_source'])>=boundary:boundary_count+=1;assert a['call_id'] in w['boundary_actions']
assert len(valid)==202 and len(windows)==272
for p,h in hashes.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
OUT=ROOT/'docs/halfyear-window-review-20261028';OUT.mkdir(parents=True,exist_ok=True);(OUT/'逐局窗口').mkdir(exist_ok=True)
backup=ROOT/'.career_sim_runner/change_backups'/('halfyear-window-review-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'));backup.mkdir(parents=True);shutil.copy2(ROOT/'docs/IMPROVEMENT_LOG.md',backup/'IMPROVEMENT_LOG.md')
for n in ('windows.json','run-index.json','summary.json','matched-choices.json','source-hashes.json','analyze.py','report.py'):
    shutil.copy2(HERE/n,OUT/n)
def cell(v):return str(v if v is not None else '未知').replace('|','/').replace('\n',' / ').replace('\r',' ')
def state(s):
    if not s:return '未知'
    return '/'.join(str(s.get(k,'?')) for k in ('level','skill','network','output','health'))
def outcome(w):return f"{w['grade']} / {'晋升'+w['post_review_level'] if w['promoted'] else '未升'}" if w['status']=='observed_review' else ('未到达' if w['status']=='not_reached' else '评审未记录')
index=['# 34个会话的逐半年窗口索引','', '状态简写：级别/技能/关系/产出/健康。每页包含原文、窗口内全部可配对选择、观察变化和原文件位置。缺失与未到达不计为失败。','', '| 会话/详情 | 环境 | 分数 | 6月 | 12月 | 18月 | 24月 | 30月 | 36月 | 42月 | 48月 |','| --- | --- | ---: | --- | --- | --- | --- | --- | --- | --- | --- |']
for r in runs:
    ws=[w for w in windows if w['session_id']==r['session_id']];sid=r['session_id'];score=(r.get('score') or {}).get('quantitative_score')
    filename=sid[:12]+'.md';index.append('| '+ ' | '.join([f'[{sid[:12]}](逐局窗口/{filename})',r['environment'],str(score if score is not None else '无终局'),*[outcome(w) for w in ws]])+' |')
    page=[f'# 会话 {sid}', '',f"环境：{r['environment']}；量化分：{score}；源目录："+' / '.join(r['folders']),'']
    for w in ws:
        page.extend([f"## 第{w['review_month']}月窗口：{outcome(w)}",''])
        if w['status']!='observed_review':continue
        page.extend([f"窗口开始：{state(w['start_status'])}；最后评审前观察：{state((w['pre_review_observation'] or {}).get('status'))}；评审后：{state(w['review_observation']['status'])}。",'',f"公开Energy支出{w['energy_spent']}；能量/主行动次数：{w['action_counts']}。",'', '评审前最后观察仍不是官方内部判定输入：最后动作、结算或摩擦可在两份观察之间发生。','', '### 评审原文','',str(w['review_observation'].get('events') or ''),'','### 本窗口全部接受且可配对的选择','','| 月 | 类型 | 情境 | 实际选择 | Skill/Network/Output/Health变化 | 配对限制 | 选择说明 | 源行号 |','| --- | --- | --- | --- | --- | --- | --- | --- |'])
        for a in w['actions']:
            limits=[]
            if not a['same_month']:limits.append('跨月')
            if not a['same_level']:limits.append('跨级')
            if a['call_id'] in w['boundary_actions']:limits.append('穿过评审结算，不作单动作晋升因果')
            src=f"{a['source']['file']}:{a['source']['line']} → {a['after_source']['line']}"
            page.append('| '+' | '.join(cell(x) for x in [a['month'],a['kind'],a['event'],a['action'],'/'.join(str(a['delta'].get(k,'?')) for k in ('skill','network','output','health')),','.join(limits) or '同月同级仍可能有隐含混杂',a.get('notes'),src])+' |')
        page.append('')
    (OUT/'逐局窗口'/filename).write_text('\n'.join(page),encoding='utf-8')
(OUT/'全部会话半年窗口索引.md').write_text('\n'.join(index),encoding='utf-8')
current_role='\n'.join(f"| {s['level']} | {s['windows']} | {s['sessions']} | {s['promotions']} | {s['grade_by_outcome']} |" for s in stats['by_environment_role'] if s['environment']=='engine=1.0.6;data=1.0.8')
monthrows=[]
for m in range(6,49,6):
    g=[w for w in cur if w['review_month']==m]
    monthrows.append(f"| {m} | {len(g)} | {sum(w['promoted'] for w in g)} | {dict(Counter(w['pre_review_level'] for w in g))} |")
monthtable='\n'.join(monthrows)
def row_for(sid,m):return next(w for w in valid if w['session_id'].startswith(sid) and w['review_month']==m)
selected=[('v21','18d1d01e',12),('v20','3e452959',12),('v21','18d1d01e',24),('v14','7009e3ff',24),('v15','fd6df20a',30),('v19.1','c556eedf',30),('v21','18d1d01e',42),('v21','18d1d01e',48),('v14','7009e3ff',42)]
sampletable='\n'.join(f"| {label}/{m}月 | {state((w['pre_review_observation'] or {}).get('status'))} | {outcome(w)} |" for label,sid,m in selected for w in [row_for(sid,m)])
report=f'''# 每6个月晋升窗口总复盘：状态、选择、预算与晋升结果

## 覆盖范围与切窗方式

全部已发现且可读取的34个会话、36个目录，来自本地、旧索引、协作者原始日志，接续按session去重。5272次接受且有后续观察的动作作为原始池；没有配对的不补造收益。共272个理论半年窗口，其中202个有明确半年奖金等级原文，62个未运行到，8个到了该月份但未记录正式评审。后两类不算晋升失败。

窗口按日志中**首次正式评审观察的时间**切割，而不只按month字段。第6月评审后的分配计入下一窗口，第48月评审后涨的属性不能作为第48月晋升原因。共有{len(assigned)}次配对动作落入已观察评审之前的窗口，{boundary_count}次穿过评审边界，单列混杂。最后评审前观察也不是内部精确判定输入，最后动作和结算可能在它与评审之间发生。

全量索引见[全部会话半年窗口索引](全部会话半年窗口索引.md)，每局一页、每个窗口有全部配对选择、说明、变化、评审原文与源行号；windows.json保留完整菜单/状态和未截断数据。环境未知的10局不冒充同版本；当前环境10局中有混合策略接续，不作为同策略受控重复。

## 当前环境：每一个日历窗口的结果

| 评审月 | 有评审局数 | 晋升次数 | 评审前职级分布 |
| --- | ---: | ---: | --- |
{monthtable}

后期样本只剩存活到该时点的局，不能把表中成功比例当作未来晋升概率。每月相同也不代表处于同职级，因此还要按职级分层。

| 评审前职级 | 评审窗口数 | 涉及会话 | 晋升次数 | 评级/结果计数 |
| --- | ---: | ---: | ---: | --- |
{current_role}

主要区别：L1的9次晋升全为C；L3的13次评审全为B、却只有7次升职；L4有17个窗口，仅4次晋升，9个A中仍有5次没升。不能把“拿下窗口”简单等同刷到A，也不能把B视为必然失败。

## 每半年到底差在哪里：具体对照

下表均为同一当前环境的**最后评审前公开观察**，格式级别/技能/关系/产出/健康，仅作历史描述，不是官方门槛。

| 运行/窗口 | 最后评审前观察 | 结果 |
| --- | --- | --- |
{sampletable}

### 第1个半年：成长与合作不能被入职交付挤掉

当前18个L1窗口中9升9未升，所有升职都是C，失败还包括C和D。多个未升局产出已3，但关系或整体发展仍弱；v20/v21也有同为关系2、产出3的成功例子。因此既不能只冲产出，也不能拟合“关系必须3”。真实选择需要在入职履约、参与学习、可持续协作与身体风险之间建立均衡。早期一次窗口错失会将后续所有高职级机会向后推。

### 第2个半年及L2阶段：补实际交付损失，同时保住合作和风险

v21第12月技能21/关系7/产出4未升；v20同月21/5/5却升。v20半年内也有不同故事与风险历史，最后动作/结算未受控，不能因此推断产出5为晋升线或关系越低越好。可确定的是技能数字大、关系数字高不自动构成晋升准备，不能忽略实际工作结果与具体反馈。

当前L2有13窗口8升，包含C和B晋升，也有C/D未升。窗口计划应依据这一局的交付/合作问题，而不是只提高奖金等级或按固定比例重复报告。

### 第3—4个半年及L3阶段：同为B也可能完全不同

v21第24月技能36/关系19/产出12未升；v14同月41/19/16升。v15第30月42/18/16仍未升，v19.1第30月40/20/13也未升，随后两局都在更晚的观察升职。能力/合作/交付共同积累与未解问题值得核对，单项产出16不是通行证。

同环境、同L3、同第24月窗口的一组具体选择：混合接续局在数据库迁移情境选择双写与分阶段切换，下一同月观察关系+1、产出不变，该窗口晋升；v21选择延期保护高峰，关系+1、产出-1，该窗口未升。它提示“只延期保安全”与“在可行条件下完成交付并控制风险”是不同路径。但两局整体输入不同，双写也有成本与前提，不能把这一个选项宣布为晋升开关。

### 后续L4阶段：先有高评级，再继续积累，仍可能错过窗口

v14第30月A未升、36月A未升、42月A才升；v17与v21第42月A未升、48月A才升。v21/17等L4第一次半年技能约60、第二次约77、第三次接近100，随故事与季度继续成长。它支持及早进入L4并持续能力/合作投资，不支持宣布有18个月固定任期或技能100门槛。没有足够样本把任期和成长速度分离。

v21第36月Output26不涨后，机械推断固定上限并按不同属性点数相加比较导师，属于错误解释；但继续对已知不兑现的目标投入也不合理。应比较当前真实目标和已观察收益，不能在“固定刷产出”和“固定停止产出”两端切换。

### L5到L6：目前新版证据不足，旧L6突出的是时间优势

当前只记录2个L5评审窗口，均未升L6；多局在48月才升L5，已无后续正式窗口。旧72.46局18月L4、36月L5、48月L6，早期晋升给它留下后续两次评审机会。不能将旧环境结果当新环境同等机会，更不能据不足样本保证每半年连升。

## 具体选择影响升级的机制与反例

全历史严格匹配环境标签、动作前职级、完整情境/菜单、目标评审月和评审前职级，有30组出现不同选择且后续晋升结果也不同。matched-choices.json逐组保留。未知环境仅探索；这些匹配没有控制完整起点/风险/半年其他动作，不是反事实因果证明。

1. **选择改变资源与能力轨迹。** 学习实践、技术贡献、有边界合作、组织责任常与眼前交付/身体代价不同。此前全历史认证、框架、协作例子支持这种取舍；不能因即时Output下降而全盘否定成长投资。
2. **选择改变实际承诺完成方式。** 分阶段交付、延期、加班、转交他人会带来不同可观察成本与后续责任，需判断方案前提是否在当前环境成立。不能只认措辞专业或折中。
3. **选择改变已有成果是否保得住。** v20第27月明知已有事故仍用加班+报告，随后来不及等30月排雷而淘汰。交付增长真实，也不能抵消严重参与风险。v21第42月先缓解风险是不同的顺序选择。
4. **同一个选择不决定整个窗口。** 同样选择工作午餐接待客户，当前环境既有该窗口升职，也有没升；同样周末赶工也有升有不升。因此不能只把一局某个“好选择”复制出来，就解释整段半年晋升。
5. **跨边界增长不能倒作原因。** 第48月刚升L5后再报告、项目增加的技能/财富/产出，只能计入终局或后续状态，不能作为推动已发生晋升的证据。

## 尽量争取每个窗口的可执行准备流程

这是一套公开信息下的通用规划，尚未实战验证，不编码故事答案、固定日期选项、经验数值门槛或隐藏公式。

- **窗口开始/新职级后**：读实际职责和刚收到的原文反馈，列出本阶段要完成的工作、需要补的能力与合作问题、未解风险。判断自己是兑现已有承诺还是争取额外成长；级别改变后重评旧收益假设。
- **窗口前半段**：尽早争取与职责相关的技术实践、真实协作和可完成责任，不把能力积累全拖到季末。可承受的小幅短期代价要和后续机会比较。每次行动后核实预期是否出现。
- **下一次真实分配机会**：把Energy和主行动名额联合规划；到期的相关风险响应先处理或显式解释变更，不能再次延期。剩余资源依据尚未满足的真实目标和实际边际反馈投入，不按原始数字大小排序。
- **窗口后半段/评审前**：优先让承诺达到可交付、可核验、能被相关人理解的状态；已有收益不兑现时及时换机制，不只反复写报告。检查合作缺口与风险损失，避免最后一刻同时补所有维度。
- **临近评审**：核对实际事件顺序、未解问题与关键工作结果；不能假定该月季度行动发生在评审之前，也不能把接受项目当已完成。
- **拿到正式评审后**：保存评级、理由、是否晋升分别记账。没升时判断是可观察交付/能力/合作仍不足、警告未解，还是证据不足；不要仅凭相邻状态断言内部任期或隐藏线。下一窗口修改假设和行动，不只复制旧理由。

## 能保证到什么程度

可以尽量减少错过窗口的可避免原因，但数据不能保证每6个月必升。当前多次A未升、B有升有未升、同选择对应不同结果，已经反驳单一评级或单一选项保证晋升的想法。后续验收应看窗口前承诺完成、能力/合作成长、风险控制、无收益重复是否减少，再看真实晋升与费用；静态测试或FT标签不构成保证。

本次没有发布新策略或收费重跑。完整记录与原始hash保留；未手工修改自动RUN_NOTES/TEST_HISTORY。验证记录见validation.json。
'''
(OUT/'每6个月晋升差异与选择规律.md').write_text(report,encoding='utf-8')
validation={'sessions':len(runs),'window_slots':len(windows),'observed_reviews':len(valid),'missing_or_not_reached_excluded':70,'accepted_actions_assigned_to_reviews':len(assigned),'cross_review_transitions_flagged':boundary_count,'all_actions_assigned_once':True,'all_action_times_precede_target_review':True,'source_files_unchanged':len(hashes),'new_api_calls':0,'promotion_causality_established':False}
(OUT/'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
with (ROOT/'docs/IMPROVEMENT_LOG.md').open('a',encoding='utf-8') as f:
    f.write(f'\n\n## 2026-10-28：全历史按真实半年评审边界细分\n\n- 用户要求每6月上升差异与选择影响。34会话/272理论窗口：202有正式原文，62未到达、8无评审记录，缺失不算失败。按首份正式评审时间切窗，不以month标签把评审后季度或终局增长倒算进晋升；{boundary_count}条跨评审净变化单列混杂。\n- 当前环境L1为18窗9升（晋升均C）、L2为13窗8升、L3全B的13窗7升、L4为17窗4升（5个A仍未升），L5仅2窗未升；分层样本非独立概率。完整前后状态、每窗全部选择与原文源行号形成34份逐局页。\n- 30组同环境标签/职级/完整情境菜单/目标评审月出现不同选择与不同晋升，只能观察关联，未控制全窗口轨迹；具体迁移与相同接待选项反例支持多机制规划而非单题必升。未拟合阈值或固定任期。\n- 保存docs/halfyear-window-review-20261028/每6个月晋升差异与选择规律.md、全部会话半年窗口索引.md、JSON与边界/hash验证。形成窗口开始、前半成长、真实分配、后半交付、临评审、评审后纠偏准备流程；未改策略或收费实跑。\n')
print(json.dumps({'report':str(OUT/'每6个月晋升差异与选择规律.md'),'run_reports':len(runs),'validation':validation},ensure_ascii=False))
