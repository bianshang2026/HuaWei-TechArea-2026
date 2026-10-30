# CareerSurvivor v9.1：可执行证据核心

Skill除了文字，还携带Python标准库程序。scripts/decision_core.py维护评审窗口、近期结果、损失和可用决策依据；scripts/controller.py提供可搬运的JSON接口。当前本地后端直接导入提交包中的同一核心，避免维护两份策略代码。

本地MCP代理仍负责在动作执行前强制检查并持久保存状态；仅提交Skill ZIP不会自动带入这个代理。云端若提供Python工具，可按references/executable.md运行附带程序；是否实际执行必须以工具结果为准。脚本不调用模型或模拟器，不修改官方环境、数据或评分。

这次保留v9决策原则，没有新增固定职级路线或伪造隐藏晋升公式。代码核验不能证明剧情选择最优或保证L10。候选版本尚无付费实跑成绩。

旧agent_loop.py、decision_support.py及ledger.md完整保留作历史参考，默认链路未使用旧预测分数排序。
