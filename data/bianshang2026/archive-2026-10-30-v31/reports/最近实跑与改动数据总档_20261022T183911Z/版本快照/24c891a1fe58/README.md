# CareerSurvivor submission

采用官方 JiuwenSwarm `agent` 模式。保留现有队名 CareerSurvivor；正式提交前由队伍核对注册队名。四个 Skills 由 manifest 指令串联，官方 runner 负责安装、MCP、执行、日志与评分。

在项目根目录使用已有环境（PowerShell）：

```powershell
$env:PATH = "$PWD\.venv311\Scripts;" + $env:PATH
.\.venv311\Scripts\python.exe -m pytest -q
.\.venv311\Scripts\python.exe -m career_sim_runner validate --submission solution
.\.venv311\Scripts\python.exe scripts\offline_mcp_smoke.py
```

离线 smoke 使用真实本地 MCP 服务、临时数据库和最低公开能量消耗选项策略，仅验证通信与控制流程，不代表 Skill 策略得分。

完整策略运行需要在现有 `.env` 中配置有效 API_BASE、API_KEY、MODEL_NAME（仓库规定评测模型 deepseek-v4-flash）。不要把密钥放进 solution 或提交包。后续由操作者执行官方 setup、启动 JiuwenSwarm，再 play；安装/运行会清理命名实例中的技能、记忆和历史，应先保存需要的数据。

```powershell
.\.venv311\Scripts\python.exe -m career_sim_runner setup
jiuwenswarm-start --name career_emu
# 在另一个终端启动一局：
.\.venv311\Scripts\python.exe -m career_sim_runner play --submission solution
```

将 solution 目录打成 zip，根层包含 solution/manifest.json、README.md、design/ 和四个 skills/。不包含 .env、.venv、数据库、日志、备份或 API Key。提交窗口内总计最多三次、每日最多一次，新提交替换旧提交；最终以截止前最新有效提交为准。本次实现不上传比赛平台。

规则来源：仓库 README.md、docs/、本地官方验证器，以及 <drive>/handbook.md。在线文档本次未能访问，不能声称已核验线上最新变更。


兼容环境迁移：控制台和 JiuwenSwarm 使用 .venv311（Python 3.11）。旧 .venv 保留作回退。页面完整实战会先运行官方包更新、distribution 数据初始化及 setup，同步失败即停止，不会继续调用模型。“同步官方环境”和“加载当前策略（无 API）”可单独运行；加载会备份实例后执行官方安装器并验证文件摘要。


本轮策略以生存为约束优化结局总体收益，包含会话收益账本与季度候选检查。decision/scripts/decision_support.py 只使用公开观察；调用协议见 decision/references/ledger.md。官方 Agent 需通过 code 工具使用它；未拦截官方 MCP 调用。75项无API测试及官方验证通过，旧日志回放识别到收益停滞；新版实际成绩和工具使用覆盖率仍需实跑验证。不要用旧局续跑代替新版本对照实验。
