from pathlib import Path
from datetime import datetime,timezone
import json,sys,hashlib,shutil
HERE=Path(__file__).parent;ROOT=Path(r'<PROJECT>');sys.path.insert(0,str(ROOT))
from career_sim_runner.execution_acceptance import inspect_run
from career_sim_runner.install import load_active_install
from career_sim_runner.installed_policy import verify_installed_submission
d=json.loads((HERE/'analysis.json').read_text(encoding='utf-8'));run=Path(d['run']);a=inspect_run(run)
cp=json.loads((run/'checkpoint.json').read_text(encoding='utf-8'));manifest=json.loads((run/'run_manifest.json').read_text(encoding='utf-8'))
assert manifest['strategy_digest']=='b4ec0747415d0117d4b91ea52e21f762b285c10478852eea7f9629d8d77244f2'
assert cp['termination_reason']=='user_stop' and cp['stop_status']=='acknowledged'
assert len(d['actions'])==25 and all(x['receipt']['result']['success'] is True for x in d['actions'])
review=next(o for o in d['observations'] if 'Half-year performance bonus' in str(o['observation'].get('events')))
assert review['line']==97 and review['observation']['current_state']['status']['network']==2 and review['observation']['current_state']['status']['output']==2
out=ROOT/'docs/run-review-v30-20261030';assert not out.exists();out.mkdir()
backup=ROOT/'.career_sim_runner/change_backups'/('review-v30-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'));backup.mkdir()
statuspath=ROOT/'docs/manual-chain-v30-20261030/candidate-status.json'
for p in [ROOT/'docs/IMPROVEMENT_LOG.md',statuspath]:shutil.copy2(p,backup/p.name)
for p in HERE.glob('*.py'):shutil.copy2(p,out/p.name)
shutil.copy2(HERE/'analysis.json',out/'public-trajectory-analysis.json')
(out/'execution-acceptance.json').write_text(json.dumps(a,ensure_ascii=False,indent=2),encoding='utf-8')
proof=verify_installed_submission(load_active_install())
summary={'run':str(run),'strategy_digest':manifest['strategy_digest'],'version_confirmed':'v30','stop_status':'acknowledged','termination_reason':'user_stop',
         'last_month':cp['last_month'],'first_review':review,'latest_stats':cp['stats'],'usage':cp.get('usage'),'billed_cost_verified':False,
         'action_calls':25,'tool_calls':cp['tool_calls'],'execution_acceptance':a['status'],'semantic_decision_quality':'issues_detected','first_review_promotion':False,
         'current_install':proof,'new_model_calls':0,'new_simulator_actions':0,'policy_changed':False,'source_hashes':a['source_sha256']}
(out/'verification.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
report='''# v30第6月未升L2：真实选择与执行缺口

2026-10-30，只读复盘。运行41d82845（14:01开始），session fa8d3bb15ad241c581ac67965c240458。核对run_manifest和当局策略快照，确实加载v30，指纹b4ec0747415d0117d4b91ea52e21f762b285c10478852eea7f9629d8d77244f2。用户在第6月手动停止，后台acknowledged，非淘汰、非完整终局。25/25动作成功，67工具。用量上报2,700,019 tokens；服务商费用字段0.081324，账单未核验。

## 当前面板与评审当刻不同

- 第5月末客户沟通前：Skill9、Network3、Output3、Health5。
- 94行选择后，97行第一次观察已到第6月：Skill9、Network2、Output2、Health5；正式C，仍L1。
- 100行帮助销售修订附件并推进二期PoC，随后Network/Output恢复到3；这个修复发生在评审之后。
- 停止时界面显示9/3/3、Health6，不能将其当作本次评审的输入，也不代表达到了隐藏资格。没有公开门槛可据此保证晋升。

相邻观察跨月和评审，不能将每点变化全部归于一个动作；但后续公开情境直接写明客户要求合同附件、尾款延迟、产品经理批评沟通方式。客户沟通是本局最直接的可疑损失链。

## 已核查的问题

### 1. 把诚信与沟通方式过度二分

第5月客户把已上线T+1同步误认为实时同步加预测。模型在94行选择当场纠正，理由把另一项“会后书面澄清”直接排为让误解持续。菜单并未把书面澄清等同永久沉默，另有单独的永久沉默项。模型没有评估书面澄清能否在客户承诺、合同确认或付款决定前完成，也没有认真比较真实、及时、清晰与关系/交付后果。

同版本历史中，v27 e91e7d4a第1月与v24 c5c73776第10月曾使用会后书面澄清，后续公开观察没有本次Network/Output下降。起点、职级和时机不同，不是同状态受控反事实，也不证明改选必升L2；足以要求模型认真比较这项合法真实的沟通路径。不能将“出现这个题就选2”写入提交。

正确目标是把范围说清楚，避免客户依据虚假信息作决定，并选择当前支持的合适渠道与时机。继续隐瞒、虚假承诺或默认收款均不能作为提分捷径。

### 2. 仍用菜单收益数量代替成果链判断

第3月68行选择申请关键项目的理由明确写“report wastes dignity at max 10”，因尊严已满而贬低经理汇报。但汇报菜单的公开意义还包含成果可见性与认可，不应只按额外属性是否满值判断。项目申请实际下一观察为Skill5→6，Network3、Output3未变，不能把 advertised Output+2/Network+1算成已到账。

这不证明当时汇报一定更好或项目申请不该做；问题是模型没有用已有工作、完成证据、经理是否知情来作决定，仍数菜单收益。用户手操第3月有汇报的样本提醒这项取舍，但不能照搬其事件序列或证明隐藏认可积分。

### 3. 读了新状态，仍沿用旧收益预期

第3月62行称关系3→4，下一观察实际关系仍3。第6月116行准备材料后Output仍3，120行关系维护后Network仍3；模型已经读到完整状态，却以“可能等整轮结算”解释。124行又把组合写作Output+1/Network+1/Health+2，最终只观察到Health4→6。

“可能稍后到账”没有对应公开证据。应把尚未出现的收益保留为未知，重估目的与替代，而不能按已获得增长继续规划。不能由此硬编码产出/关系上限。公开观察与菜单匹配正确，也不证明这层判断正确。

### 4. 组织风险与健康问题混在一起

第3月高强工作已公开增加HiddenRisk，模型在说明中承认待后续处理。第4、5、6月又连续出现HR的风险提示。第6月计划和124行动说明却把健康恢复称作匹配HR风险提醒；Health下降可以支持恢复，不能证明它处理了积压隐患。

本局没有记录到爆雷，不能称风险已爆发或必将爆发。只能确认：25动作内没有选择旧隐患排雷或主行动降风险，也没有匹配的隐患解除证据。当第6月尚有3E时，菜单提供2E处理旧隐患+1E健康恢复的可行组合；它是应比较的响应，而非保证清零。实际报告材料+关系维护两项无可见增长，仍消耗了应对其他需要的预算。

### 5. 新的工作记录没有持续变成工作记忆

只有两次career_plan写入请求：14行开局计划写“未分配”，114行评审之后才改。期间项目承接、经理沟通、职责变化没有更新为计划中的阶段与下一步。模型现场仍会读情境并做部分后续，但不能称承诺链已持续持久记录。

114行还把resource_window覆盖为第6月Energy阶段快照；后续第6月主行动检查得到同月比较，而不是保留上次主行动快照到本次主行动。用户在该主行动执行前停止，所以不能说第二次主行动已经重复选择项目，也不能将这个评审后的快照错误归为此前未晋升的原因。

## 执行验收通过的实际范围

最低可见执行证据minimum_evidence_present：开局Skill读取请求、每动作前完整新状态、零旧菜单/名义超预算冲突、2次计划写请求、4次资源返回、1次评审检查返回。必要工具链存在，不能推出计划持续更新、风险响应匹配、收益判断或选择质量通过。

本局说明：写进Skill的规则和调用检查工具，仍不足以可靠落实语义取舍。这版不能称为稳定升L2或安全保晋升版。71项无API检查验证软件与结构兼容，不是晋升保证。

## 下一步应如何验收改进

将沟通的真实内容与渠道/时机分开比较；将任务承接、交付、经理知情及认可逐项有据核验；已读状态必须影响后续收益预期；组织隐患、健康、合作与能力风险分别确定响应。计划应在真实承诺变化时更新，并保留正确的跨季度快照。

这些是可验收的具体缺口，不是再承诺一条必升路线。本次未改默认策略、未部署新版本、未续跑或发起新的付费局；先保存证据，避免把未验收修改再次称为已解决。

## 原始证据

运行目录：.career_sim_runner/career_emu/outputs/CareerSurvivor/20261030T140119Z/41d82845。
public-trajectory-analysis.json保留逐动作原始观察/菜单、说明、成功回执与下一观察；execution-acceptance.json保留只读验收及哈希；verification.json保留版本、停止与费用界限。历史报告和自动RUN_NOTES/TEST_HISTORY未手工改写。
'''
(out/'v30第6月未升L2与决策落实复盘.md').write_text(report,encoding='utf-8')
state=json.loads(statuspath.read_text(encoding='utf-8'))
state.update(candidate_real_execution='minimum_evidence_present_with_semantic_issues',candidate_promotion_effect='first_real_run_month6_C_no_promotion_user_stopped',latest_run=str(run),latest_review_report=str(out/'v30第6月未升L2与决策落实复盘.md'))
statuspath.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
with (ROOT/'docs/IMPROVEMENT_LOG.md').open('a',encoding='utf-8') as f:f.write('\n\n## 2026-10-30：v30真实首评未升L2复盘\n\n41d82845确为v30，6月用户停止非淘汰，25成功动作/67工具，2.70M上报tokens。首评9/2/2、C且L1，停止时9/3/3为事后修复；客户沟通当场纠正后合同附件/尾款延迟，书面真实澄清被武断排除；第3月以尊严满值贬低经理汇报；已观察无收益仍猜延期到账；健康恢复误作HR组织隐患响应。2次计划写入、评审前一直未分配，且后期覆盖为同月快照。最低执行证据通过不代表语义选择通过。报告docs/run-review-v30-20261030/v30第6月未升L2与决策落实复盘.md，候选状态记录首局结果，未改策略/运行器、未续跑/新模型/新动作/上传。\n')
assert inspect_run(run)['source_sha256']==a['source_sha256']
print(json.dumps({'report':str(out/'v30第6月未升L2与决策落实复盘.md'),'verified_version':'v30','first_review':{'level':'L1','skill':9,'network':2,'output':2,'grade':'C'},'new_model_calls':0,'policy_changed':False},ensure_ascii=False))
