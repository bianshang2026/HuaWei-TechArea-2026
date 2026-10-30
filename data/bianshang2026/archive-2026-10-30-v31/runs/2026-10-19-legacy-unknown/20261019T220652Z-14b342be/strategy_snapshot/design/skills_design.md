# Skill 与 Agent 设计

## 框架
正式执行入口为官方 `python -m career_sim_runner play --submission solution`，并非自定义的模型循环。JiuwenSwarm 加载 manifest 的 instruction 至 IDENTITY.md，再加载 observer、risk、planner、decision 四个 Skill。单 Agent 顺序分析，同一会话每次只提交一个动作，避免并发重复写入。

observer 输出可见状态与精确 choice；risk 输出可行性、风险证据和未知信息；planner 输出季度目标与下次半年评审准备；decision 汇总选择、简短 notes，再调用 MCP。每个动作之后重新观察，季度主行动与能量阶段由当前事件判定。

## 约束
公开 MCP 工具 new_game、observe、take_action、show_employee_handbook、check_latest_logs 是唯一策略状态来源。活动游戏不重开；不读取数据集、隐藏计数器或模拟器数据库作策略依据。Health/Dignity 低于 3 是策略保守警戒值，不是官方失败阈值。

季度 Energy=3、不结转，主行动最多一次；评审和晋升每 6 月；总时长 48 月。健康、尊严、技能、关系、产出、财富需要平衡；不能以刷单项代替长期生存。

## 恢复与审计
失败或超时先观察并读取最近日志。超时可能已提交，不盲重放。连续两次恢复失败报告基础设施问题。只有明确 ending_score 能确认结局；记录完整结果及 DONE。可选 agent_loop.py 使用相同公开数据协议，支持注入 tool 和 policy，用于本地自动测试；它不替代比赛要求的 JiuwenSwarm。

## 依据与差异
用户提供的 handbook.md 属于模拟器规则资料，其中列明 0–10 的健康/尊严、季度预算和隐藏信息边界。绩效奖金在 handbook 与仓库 docs/rules.rst 描述不同，策略不硬编码奖金数值，运行时以 MCP handbook 与实际反馈核对。排行榜及工程评审权重未获得完整官方数值，不自行编造。


## 全程目标与可执行收益核对

以不被淘汰为约束，比较剩余职业生涯的最终净收益；健康高不等于能扛住弱考核，不盲目为满健康或单次属性增长牺牲晋升窗口。比较眼前、下次评审、结局三个时间尺度，纳入晋升后的工资、机会成本、可逆性与不确定性。没有可信数值时不伪造概率、隐藏权重或阈值。

decision/scripts/decision_support.py 为随 Skill 提交的标准库工具，经官方 Agent 的 code 工具调用，保存仅来源于公开观察的会话账本，计算真实增量、区分跨月混杂、记录弱考核，并对候选进行合法性/生存/历史零收益检查。可比较有证据的最终净得分区间，但该区间是模型假设，不是官方公式。直接 MCP 工具并未被拦截；代码工具不可用时显式降级为同样的人工账本，不能宣称硬强制已执行。实际调用覆盖率及成绩需下一次授权实跑验证。
