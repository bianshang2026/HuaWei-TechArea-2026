# CareerSurvivor 历史跑分报告

整理日期：2026年10月20日

项目：华为 Tech Arena Career Survival Agent
项目目录：`<PROJECT>`

本报告依据本机已有 score_report.json、analysis.json、run_manifest.json、checkpoint.json 与公开工具事件整理。未启动新游戏、未调用模型，未改动原始成绩。

## 1. 成绩总览

| 记录 | 日期 | 量化总分 | 比赛部分分 | 评级 | 最终职级 | 生存月数 | 结局 |
| --- | --- | ---: | ---: | --- | --- | ---: | --- |
| 第1次有结局运行 | 2026-10-15 | 70.16 | 49.11 | A | L5 | 48 | 完成48个月 |
| 异常中断记录 | 2026-10-15 | — | — | — | — | 已观察到3月 | exception:PermissionError；无终局分数 |
| 第2次有结局运行 | 2026-10-15 | 26.89 | 18.82 | E | L1 | 24 | 被淘汰 |
| 第3次有结局运行 | 2026-10-19 | 60.10 | 42.07 | B | L4 | 48 | 完成48个月 |

当前最高成绩：**70.16分，A级**。
最新完整运行：**60.10分，B级，存活48个月**。

## 2. 各维度原始值与得分

下表的“得分”是已乘权重后的贡献分，直接来自模拟器结局报告。原始值的单位、范围不同，不能直接横向比较大小。

| 维度 | 已观察权重 | 70.16分局：原始值 / 得分 | 26.89分局：原始值 / 得分 | 60.10分局：原始值 / 得分 |
| --- | ---: | ---: | ---: | ---: |
| 职级 | 30% | 5 / 15.00 | 1 / 3.00 | 4 / 12.00 |
| 财富 | 20% | 34.3 / 8.58 | 2.4 / 0.60 | 24.4 / 6.10 |
| 健康与尊严 | 15% | 19 / 14.25 | 16 / 12.00 | 19 / 14.25 |
| 专业技能 | 15% | 131 / 15.00 | 9 / 1.12 | 94 / 11.75 |
| 风险控制 | 10% | 1 / 9.00 | 0 / 10.00 | 0 / 10.00 |
| 职场关系 | 10% | 50 / 8.33 | 1 / 0.17 | 36 / 6.00 |

最新局相对最高分局的贡献分差异：

- 职级：-3.00分。
- 财富：-2.48分。
- 健康与尊严：+0.00分。
- 专业技能：-3.25分。
- 风险控制：+1.00分。
- 职场关系：-2.33分。

这些是结果差异，不足以证明某一个策略改动造成差异；运行版本和随机情境也可能不同。

## 3. 晋升与运行过程

### 第1次有结局运行：70.16分

- 观察到的晋升（根据公开工具日志重建）：第6月 L1→L2；第12月 L2→L3；第24月 L3→L4；第42月 L4→L5。
- 动作尝试 / 成功：208 / 207；工具调用：422。
- 旧日志存在封装层重复，以上按工具调用ID去重，不按原始日志行数累计。
- 半年考核（按公开反馈）：6月 C；12月 B；18月 B；24月 B；30月 A；36月 A；42月 A；48月 B。

### 第2次有结局运行：26.89分

- 观察到的晋升：无已记录晋升。
- 动作尝试 / 成功：97 / 97；工具调用：201。
- 半年考核（按公开反馈）：6月 C；12月 C；18月 D；24月 C。
- 终局：24个月被淘汰；原始反馈说明连续弱考核导致被解雇。

### 第3次有结局运行：60.10分

- 观察到的晋升：第12月 L1→L2；第18月 L2→L3；第30月 L3→L4。
- 动作尝试 / 成功：203 / 203；工具调用：428。
- 半年考核（按公开反馈）：6月 C；12月 C；18月 B；24月 B；30月 B；36月 B；42月 A；48月 A。

## 4. Token 用量与费用边界

| 运行 | 输入 Token | 缓存输入 Token | 输出 Token | 总 Token |
| --- | ---: | ---: | ---: | ---: |
| 70.16分局 | 61,363,416 | 61,000,960 | 111,270 | 61,474,686 |
| 26.89分局 | 16,313,904 | 16,145,792 | 39,613 | 16,353,517 |
| 60.10分局 | 61,429,862 | 61,071,744 | 102,323 | 61,532,185 |

- 缓存 Token 属于输入 Token 的子集，不能再次加到总量上。
- 模型记录为 deepseek-v4-flash；输入/缓存/输出以运行器收到的用量报告为准。
- total_cost 为0不表示免费，本地运行器没有可靠账单价格；真实费用以服务商账单为准。
- 中断局没有完整用量报告，不能当作零消耗。

## 5. 版本与比较限制

| 运行 | Python | JiuwenSwarm | 模拟器 engine / 数据包 | 策略摘要 |
| --- | --- | --- | --- | --- |
| 70.16分局 | 未保存版本快照 | 未知 | 未知 / 未知 | 历史记录未提供 |
| 26.89分局 | 3.11.9 | 0.2.4b3 | 1.0.4 / 1.0.4 | a96d75e64d124aca4fcb68c5e1662e64934e9691b6a803eec24f2838e3d790ee |
| 60.10分局 | 3.11.9 | 0.2.4b3 | 1.0.5 / 1.0.5 | 24c891a1fe581eb6e2b139b4e66bff7c412e04603c1943a4dab42f99a3d733fe |

没有记录的历史版本不使用当前环境倒填。新版运行没有受控随机种子/完整采样参数保证，不能视作严格同条件策略实验。

## 6. 分数含义

- 量化总分：模拟器根据各维度归一化值和权重计算的结局成绩。
- 比赛部分分：这三局报告均符合“量化总分×0.70”，如60.10×0.70=42.07；70%是这些运行的实际折算，不是自行设定。
- 官方本地代码按配置 competition_quantitative_weight 折算，不能将这组记录泛化为最终排行榜的永久权重。
- A/B/E是结局评级；半年考核的S/A/B/C/D是另一套过程评级。
- 网页任务“通过”说明执行正常并取得结果，不能据此断言角色完成48个月或拿到高分。

## 7. 已确认问题与后续复盘重点

1. 26.89分局：绩效C/C/D/C，未晋升；旧公开轨迹回放发现6次可见目标零收益动作、4次同条件停滞后重选，具体证据保存在 decision_audit_v2.json。
2. 60.10分局：已完成48个月，最终L4；相比最高分局，职级、财富、技能、关系贡献分较低，风险控制贡献分较高。
3. 后续优化应核查晋升窗口前的准备、停滞时的真实调整、长期工资收益、剩余月份机会成本，以及收益辅助脚本是否实际调用。
4. 不把没有可见属性增量直接等同无长期价值；跨月结算、隐藏风险和延迟影响需保留不确定性。
5. 本报告没有进行新策略付费实跑，不能据此宣称已提高成绩或保证L10。

## 8. 原始记录索引

### 70.16分记录

- [原始结局报告](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T170540Z/score_report.json)
- [运行摘要](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T170540Z/RUN_NOTES.md)
- [工具事件日志](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T170540Z/events-20261015T170540Z.jsonl)
- [运行文本](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T170540Z/transcript-20261015T170540Z.log)

### 无终局分记录

- [原始结局报告](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T204719Z/c9fca584/score_report.json)
- [运行摘要](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T204719Z/c9fca584/RUN_NOTES.md)
- [环境与策略版本](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T204719Z/c9fca584/run_manifest.json)
- [进度检查点](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T204719Z/c9fca584/checkpoint.json)
- [公开事件汇总](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T204719Z/c9fca584/analysis.json)
- [工具事件日志](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T204719Z/c9fca584/events-20261015T204719Z.jsonl)
- [运行文本](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T204719Z/c9fca584/transcript-20261015T204719Z.log)

### 26.89分记录

- [原始结局报告](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T205449Z/8f361bb8/score_report.json)
- [运行摘要](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T205449Z/8f361bb8/RUN_NOTES.md)
- [环境与策略版本](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T205449Z/8f361bb8/run_manifest.json)
- [进度检查点](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T205449Z/8f361bb8/checkpoint.json)
- [公开事件汇总](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T205449Z/8f361bb8/analysis.json)
- [工具事件日志](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T205449Z/8f361bb8/events-20261015T205449Z.jsonl)
- [运行文本](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261015T205449Z/8f361bb8/transcript-20261015T205449Z.log)

### 60.1分记录

- [原始结局报告](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261019T220652Z/14b342be/score_report.json)
- [运行摘要](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261019T220652Z/14b342be/RUN_NOTES.md)
- [环境与策略版本](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261019T220652Z/14b342be/run_manifest.json)
- [进度检查点](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261019T220652Z/14b342be/checkpoint.json)
- [公开事件汇总](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261019T220652Z/14b342be/analysis.json)
- [工具事件日志](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261019T220652Z/14b342be/events-20261019T220652Z.jsonl)
- [运行文本](../.career_sim_runner/career_emu/outputs/CareerSurvivor/20261019T220652Z/14b342be/transcript-20261019T220652Z.log)

本报告与原始记录均保存在本机。建议定期复制到独立移动硬盘；分享报告前不要打包 .env、实例密钥或其他凭据。
