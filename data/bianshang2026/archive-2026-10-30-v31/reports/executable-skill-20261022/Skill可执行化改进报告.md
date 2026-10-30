# Skill可执行化改进报告（v9.1，2026-10-22）

现在Skill包包含实际运行的Python决策核心，本地后端直接导入这份代码。此前本地已有动作检查和记忆，但提交Skill中的旧辅助脚本没有自动接入；本次修正代码与提交包分离的问题。模型负责剧情判断，程序负责公开事实、评审窗口、实际变化及已覆盖条件的核验。

## 本次实现

- scripts/decision_core.py：由原有v9实际运行模块迁入，文本与备份一致，没有暗中改动晋升策略。计算近8次评审、近24次结果、未修复损失、依据和季度结构化提案检查。
- career_sim_runner/decision_review.py：仅加载提交目录的同一核心。测试确认函数执行位置就在Skill包，非另一份复制代码。
- scripts/controller.py：Python标准库JSON接口，可脱离项目运行。接收observe或transition，输出新state、decision_support和候选提案检查；没有网络、模型、模拟器调用或自动动作派发。
- 只在明确官方success=true后记入转换；同一最后sequence和内容不重复入账，跨会话、乱序、已知前状态不匹配、回退月份均报错。保留真实已接受动作，即使其notes不符合本地格式；不把格式失误伪装成未执行。
- 跨月净变化仍标记混杂；升职清理旧边际假设。独立CLI由Agent在自己的可写目录保存返回state，本地默认MCP代理已有持久化和锁，无需重复调用CLI。
- 核心纳入执行摘要和每局源码快照；改动后不混合续跑旧实验。Skill入口及可执行协议明确调用条件，旧score-range辅助逻辑未启用。

## 验证结果

- 全量187项测试通过，比原165项新增22项；Ruff通过。
- 搬到含空格的其他目录，使用Python -I -S隔离项目和第三方包，CLI仍成功；无需API Key。
- 官方验证器overall_ok=True；真实官方stdio临时数据库链路通过，包含执行前阻断、合法动作、一次性反馈、季度Energy和主行动。协议测试不作为48月策略成绩。
- 确认后台空闲后备份实例并安装v9.1；当前后台执行摘要核对通过，安装文件与源Skill一致，原网页可访问且JavaScript语法通过。
- API环境文件未变，未改官方引擎/数据/评分，新增模型调用0；64.39历史局原始事件与成绩hash未变，旧脚本原样保留。

## 能力边界与下一步

这次增加的是可执行能力的可移植性和接入验证，没有新付费成绩，不能据此说晋升更快、已达L10或淘汰风险消失。程序可检查选择合法、依据与公开事实兼容，但无法证明剧情语义最优、隐藏晋升门槛或长期收益预测正确。通过程序检查不等于一定值得执行。

官方提交是Skill文件夹ZIP，Agent Skills规范允许scripts。云端需要提供Python工具且Agent实际调用；ZIP不会自动安装本地MCP代理或强制执行钩子。云端脚本调用尚未实测，无工具时必须说明能力降级。完整动态决策效果、模型持续遵循、分数和费用仍需API实跑验证，本次未发起。

本次在线核查发现，官方main文档当前写deepseek-v4.1-flash，本机仍为用户已配置的deepseek-v4-flash；没有擅自更换模型或Key。是否切换及服务商模型可用性需在下一次实跑前核对。此变化与本次纯代码核验分别记录。

## 留存

- 策略摘要：0e31c7e39a6ba50dd87d65f5c1a479ec554f91a69f44906638389ce3e04b52c5
- 执行摘要：1cb87d26e545b875089f0ae81498ef3a58a83121b3e829663c30e0196c289a44
- 完整备份：<PROJECT>\.career_sim_runner\change_backups\executable-skill-20261022T165942Z
- change_record.json：实际加载、安装一致性、历史hash和备份位置。
- validation_outputs.json：测试、官方验证器和真实MCP协议输出。

公开依据：

- https://agentskills.io/specification （scripts可承载可执行代码，具体语言由宿主支持）
- https://raw.githubusercontent.com/RAI-Internal/techarena-career-sim/main/docs/index.rst （提交Skill ZIP及当前模型名称）
- https://raw.githubusercontent.com/RAI-Internal/techarena-career-sim/main/docs/mcp.rst （公开工具及开发期其他Agent接入）
