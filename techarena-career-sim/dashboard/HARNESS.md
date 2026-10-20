# 本地运行与实验改进

正式执行仍使用 JiuwenSwarm + 官方 MCP + solution Skills。本地新增控制、记录和分析；不修改模拟器规则或评分。这些本地改进不保证随 Skills ZIP 进入云端评测。

## 运行限制与停止

页面可设置动作调用数、总工具调用数、运行分钟数、无消息秒数、无公开状态进展秒数、已上报总 token 数。token=0 为关闭该项。限制以观测事件为依据；正在执行的工具/模型请求以及延迟上报可能使实际用量超过设置值，不是精确金额硬上限。未知费用不显示为免费。

停止时运行器使用同一 channel、mode、JiuwenSwarm 会话发出 chat.interrupt，并等待匹配 request_id 的 chat.interrupt_result。页面区分请求中、后端已确认、未确认；后端确认仍不代表供应商正在进行的请求立刻停止计费。断线也会尝试中断，并保存证据；不会盲目重发动作或自动开新局。

## 续跑与绑定

只有保存了验证过的模拟器 session_id、原策略内容摘要、环境包版本、数据库路径与 JiuwenSwarm 会话的实验可以续跑。环境或策略变化、缺少确认停止、已有结局时拒绝续跑。续跑跳过安装器，保留原会话。旧实验没有完整绑定，不自动迁移成可续跑实验。

跨进程锁防止控制台和命令行同时运行官方 Agent。评分不再使用“数据库最新一局”或模型生成的分数回退；结果缺失时明确失败。新局在运行目录保存策略快照和 run_manifest.json；不复制 .env 或 API Key。

## 复盘与比较

checkpoint.json 保存最新公开状态和限制退出原因；analysis.json 汇总公开 MCP 工具证据，并按 tool_call_id 去重，记录晋升时间线与各月最后观察状态。它不推断隐藏阈值、不把模型自述当真实效果。只记录公开事件轨迹，最后观察不一定等于月末最终结算。

网页支持两次实验比较与 JSON 导出。历史记录缺少策略/环境版本时明确标未知；环境或模型不同提示不可直接比较。即使已记录的环境相同，随机种子与采样参数未受控，单次分数差也不能证明策略更优。

默认新局保持官方更新流程；取消页面“新局前同步更新”可固定当前环境用于本地实验。续跑不会更新环境。更新前后的实验分开解释。

CLI 示例（在项目根目录使用 .venv311）：

```powershell
.\.venv311\Scripts\python.exe -m career_sim_runner play --submission solution --max-actions 300 --max-tool-calls 1000 --timeout-s 7200 --idle-timeout-s 180 --no-progress-timeout-s 600
.\.venv311\Scripts\python.exe -m career_sim_runner play --continue
.\.venv311\Scripts\python.exe scripts\analyze_run.py --events <events.jsonl> --output <analysis.json>
```

实战命令会调用模型并计费；本次开发验证只用模拟 WebSocket 消息、离线旧日志和本地 MCP，不运行付费实战。停止协议的在途付费请求行为仍需未来受控实测，不虚报已验证节省或冲分效果。
