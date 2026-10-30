# Fusion v1 详细运行报告

整理日期：2026-10-20；时间均转换为英国当地时间（Europe/London）。

## 1. 最终结果

- 量化总分：**58.48**；比赛部分分：**40.93**。
- 评级：**C**；最终职级：**L4**。
- 结局：completed；存活48个月；退出码0。
- 运行开始：2026-10-20T20:20:48+01:00。
- 报告生成：2026-10-20T20:36:36+01:00。
- 从实验目录创建到评分约15分47秒；不含网页之前的准备时间。
- 内部观察到第49月是结局状态，不代表完成49个模拟月。

## 2. 六维得分

| 维度 | 原始值 | 权重 | 加权贡献分 |
| --- | ---: | ---: | ---: |
| 职级 | 4 | 30% | 12.00 |
| 财富 | 16.4 | 20% | 4.10 |
| 健康与尊严 | 20 | 15% | 15.00 |
| 技能 | 91 | 15% | 11.37 |
| 风险控制 | 0 | 10% | 10.00 |
| 关系 | 36 | 10% | 6.00 |

原始值量纲不同，不能直接按数字大小排序。分项四舍五入可能使显示合计与官方总分差0.01；总分以模拟器字段为准。产出影响过程，但此结局没有单列产出评分项。

## 3. 晋升与考核窗口

| 评审月份 | 评审前职级 | 技能 | 关系 | 产出 | 健康/尊严 | 后续职级 |
| --- | --- | ---: | ---: | ---: | --- | --- |
| 6 | L1 | 9 | 3 | 2 | 10/10 | L1 |
| 12 | L1 | 9 | 3 | 3 | 6/10 | L2 |
| 18 | L2 | 21 | 7 | 6 | 7/10 | L3 |
| 24 | L3 | 34 | 18 | 12 | 10/10 | L3 |
| 30 | L3 | 42 | 20 | 14 | 8/10 | L4 |
| 36 | L4 | 55 | 33 | 21 | 10/10 | L4 |
| 42 | L4 | 70 | 36 | 26 | 10/10 | L4 |
| 48 | L4 | 85 | 36 | 24 | 8/10 | L4 |

评审前值为触发评审的最后故事动作之前的观察；该动作、月结仍可能改变属性，不能冒充隐藏公式的精确输入。
- 晋升轨迹：12月L1→L2；18月L2→L3；30月L3→L4。

## 4. 资源投入与执行

- 动作尝试212次；成功202次；工具调用428次。
- 错误工具名尝试不等于成功动作；不要用网页任务“通过”替代生存结果或成绩判断。

| 季度行动 | 记录次数 |
| --- | ---: |
| Health recovery | 12 |
| Prepare report materials | 15 |
| Network maintenance | 8 |
| Apply for a key project | 10 |
| High-intensity work | 1 |
| Build a mentorship | 3 |
| Skill learning | 1 |
| Defuse legacy risk | 5 |
| Lay low and reduce risk | 4 |

上表按观察前后配对的尝试计数，可能包含失败后重试，不全部等同已接受动作。成功动作和审计单独按公开结果核对。

## 5. 用量与运行环境

- 输入Token：51,528,276；其中缓存输入：51,213,440。
- 输出Token：67,706；总Token：51,595,982。
- 缓存属于输入子集，不能重复加总。记录里的费用0不代表免费；真实账单未核验。
- 模型记录：`deepseek-v4-flash`；环境：`{"python": "3.11.9", "packages": {"jiuwenswarm": "0.2.4b3", "career-emulator-engine": "1.0.5", "career-emulator-techarena": "1.0.5", "fastmcp": "2.14.7"}}`。
- 策略摘要：`8d09e37b58a5a094d72ca60111ef3f397156c980e9efbf7d31d2d97dc6a13d53`。
- 游戏会话：`d4857279211348149a1d8d8f83db0357`；驱动会话：`career-sim-runner-b22f6c58c91b`。

## 6. 复盘结论

- 发展收益偏低：最终财富16.4、Skill91、关系36；12次健康恢复，存在5次45月前健康≥7的恢复候选。
- 21月轻度风险采用排雷、恢复和低调行动整季防守；严重预警阶段的排雷则有依据，不能一概取消。
- 仍按不同量纲的原始数字判断短板；出现10次工具名拼接尝试。详细复盘及候选并不证明换动作必晋升。

## 7. 原始记录

- [官方结果报告](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T192048Z/b46ee80b/score_report.json)
- [环境与策略版本](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T192048Z/b46ee80b/run_manifest.json)
- [公开事件汇总](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T192048Z/b46ee80b/analysis.json)
- [最后检查点](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T192048Z/b46ee80b/checkpoint.json)
- [自动摘要](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T192048Z/b46ee80b/RUN_NOTES.md)
- [完整工具事件](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T192048Z/b46ee80b/events-20261020T192048Z.jsonl)
- [运行文本](<PROJECT>/.career_sim_runner/career_emu/outputs/CareerSurvivor/20261020T192048Z/b46ee80b/transcript-20261020T192048Z.log)

本报告由已有证据生成，没有启动新游戏、修改原始成绩或核验服务商账单。
