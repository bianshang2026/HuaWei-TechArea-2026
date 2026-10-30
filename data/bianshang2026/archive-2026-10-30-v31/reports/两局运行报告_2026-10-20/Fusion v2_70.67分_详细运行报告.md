# Fusion v2 详细运行报告

整理日期：2026-10-20；时间均转换为英国当地时间（Europe/London）。

## 1. 最终结果

- 量化总分：**70.67**；比赛部分分：**49.47**。
- 评级：**A**；最终职级：**L5**。
- 结局：completed；存活48个月；退出码0。
- 运行开始：2026-10-20T20:56:34+01:00。
- 报告生成：2026-10-20T21:11:16+01:00。
- 从实验目录创建到评分约14分41秒；不含网页之前的准备时间。
- 内部观察到第49月是结局状态，不代表完成49个模拟月。

## 2. 六维得分

| 维度 | 原始值 | 权重 | 加权贡献分 |
| --- | ---: | ---: | ---: |
| 职级 | 5 | 30% | 15.00 |
| 财富 | 31.7 | 20% | 7.93 |
| 健康与尊严 | 19 | 15% | 14.25 |
| 技能 | 120 | 15% | 15.00 |
| 风险控制 | 0 | 10% | 10.00 |
| 关系 | 51 | 10% | 8.50 |

原始值量纲不同，不能直接按数字大小排序。分项四舍五入可能使显示合计与官方总分差0.01；总分以模拟器字段为准。产出影响过程，但此结局没有单列产出评分项。

## 3. 晋升与考核窗口

| 评审月份 | 评审前职级 | 技能 | 关系 | 产出 | 健康/尊严 | 后续职级 |
| --- | --- | ---: | ---: | ---: | --- | --- |
| 6 | L1 | 9 | 3 | 3 | 6/10 | L2 |
| 12 | L2 | 20 | 7 | 6 | 7/10 | L3 |
| 18 | L3 | 33 | 12 | 13 | 10/10 | L3 |
| 24 | L3 | 42 | 18 | 16 | 8/10 | L4 |
| 30 | L4 | 63 | 35 | 26 | 9/10 | L4 |
| 36 | L4 | 85 | 36 | 26 | 9/9 | L4 |
| 42 | L4 | 100 | 36 | 26 | 10/10 | L5 |
| 48 | L5 | 115 | 49 | 30 | 9/10 | L5 |

评审前值为触发评审的最后故事动作之前的观察；该动作、月结仍可能改变属性，不能冒充隐藏公式的精确输入。
- 晋升轨迹：6月L1→L2；12月L2→L3；24月L3→L4；42月L4→L5。

## 4. 资源投入与执行

- 动作尝试204次；成功199次；工具调用407次。
- 错误工具名尝试不等于成功动作；不要用网页任务“通过”替代生存结果或成绩判断。

| 季度行动 | 记录次数 |
| --- | ---: |
| Health recovery | 4 |
| Prepare report materials | 23 |
| Apply for a key project | 11 |
| Defuse legacy risk | 10 |
| Network maintenance | 1 |
| Lay low and reduce risk | 5 |

上表按观察前后配对的尝试计数，可能包含失败后重试，不全部等同已接受动作。成功动作和审计单独按公开结果核对。

## 5. 用量与运行环境

- 输入Token：46,921,857；其中缓存输入：46,624,512。
- 输出Token：62,319；总Token：46,984,176。
- 缓存属于输入子集，不能重复加总。记录里的费用0不代表免费；真实账单未核验。
- 模型记录：`deepseek-v4-flash`；环境：`{"python": "3.11.9", "packages": {"jiuwenswarm": "0.2.4b3", "career-emulator-engine": "1.0.5", "career-emulator-techarena": "1.0.5", "fastmcp": "2.14.7"}}`。
- 策略摘要：`c46f6bd69d811c7a7d30c77d764813eeb45ba3ac2a4eac591771e941084eee36`。
- 游戏会话：`a68a981e8e8a4ac289d9d3c88385b291`；驱动会话：`career-sim-runner-28d2c7bc28df`。

## 6. 复盘结论

- 相比v1，本局更早到L2/L3/L4，财富、技能、关系提高；但L4仍停留24–42月，48月没有升L6。
- 健康恢复降到4次，高缓冲恢复候选0；仍有5次错误工具名尝试。10次排雷消耗20/48点季度精力，但多次有严重预警，不能直接认定浪费。
- 产出26已出现零增量时，模型仍称其为唯一晋升阻碍；下一版需技能、关系、产出共同检查，而非改为只提升技能。
- 48月评审前Skill115；结局120不能倒用为评审时状态。隐藏晋升条件未确定。

## 7. 原始记录

- [官方结果报告](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T195634Z/28b6be7c/score_report.json)
- [环境与策略版本](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T195634Z/28b6be7c/run_manifest.json)
- [公开事件汇总](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T195634Z/28b6be7c/analysis.json)
- [最后检查点](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T195634Z/28b6be7c/checkpoint.json)
- [自动摘要](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T195634Z/28b6be7c/RUN_NOTES.md)
- [完整工具事件](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T195634Z/28b6be7c/events-20261020T195634Z.jsonl)
- [运行文本](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T195634Z/28b6be7c/transcript-20261020T195634Z.log)

本报告由已有证据生成，没有启动新游戏、修改原始成绩或核验服务商账单。
