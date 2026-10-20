"""Human-readable derivatives of locally persisted experiment evidence."""
import json
from pathlib import Path


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def write_run_notes(directory: Path) -> None:
    report = read_json(directory / 'score_report.json')
    checkpoint = read_json(directory / 'checkpoint.json')
    manifest = read_json(directory / 'run_manifest.json')
    score = report.get('ending_score') or checkpoint.get('ending_score') or {}
    usage = report.get('token_usage') or checkpoint.get('usage') or {}
    lines = ['# 本地测试记录', '',
             f'- 记录时间：{report.get("scored_at") or checkpoint.get("updated_at") or manifest.get("created_at", "未知")}',
             f'- 会话：{report.get("session_id") or checkpoint.get("session_id") or "尚未绑定"}',
             f'- 状态：{checkpoint.get("status") or manifest.get("status") or "历史记录"}',
             f'- 结束原因：{report.get("termination_reason") or checkpoint.get("termination_reason") or "无已记录异常"}',
             f'- 后端停止确认：{checkpoint.get("stop_status", "历史记录未提供")}',
             f'- 策略版本：{manifest.get("strategy_digest", "历史记录未提供；不能倒填当前版本")}',
             f'- 模型：{manifest.get("model", "历史记录未提供")}',
             f'- 已观察月份：{checkpoint.get("last_month", "未记录")}',
             f'- 动作 / 工具：{checkpoint.get("action_calls", "未记录")} / {checkpoint.get("tool_calls", "未记录")}', '',
             '## 结果', '',
             f'- 量化分：{score.get("quantitative_score", "未取得终局分数")}',
             f'- 比赛部分分：{score.get("competition_partial_score", "未知")}',
             f'- 等级：{score.get("grade", "未知")}',
             f'- 生存月数：{score.get("survival_months", "未取得终局")}', '',
             '## 用量', '',
             f'- 已上报总 Token：{usage.get("total_tokens") or "未知（不能视为零消耗）"}',
             '- 费用以服务商账单为准；报告中的 0 元不能证明免费。', '',
             '## 原始证据', '',
             '- 本文是摘要，原始 JSON / JSONL / 日志才是核查依据。',
             '- score_report.json：结果；checkpoint.json：进度与停止状态。',
             '- run_manifest.json：环境和策略版本；strategy_snapshot：当次策略快照（历史记录可能没有）。',
             '- events-*.jsonl：工具事件；transcript-*.log：运行文本。',
             '- 断电或强制结束时可能没有最终报告，已有检查点和事件记录仍应保留。', '']
    (directory / 'RUN_NOTES.md').write_text('\n'.join(lines), encoding='utf-8')


def refresh_records(root: Path) -> int:
    outputs = root / '.career_sim_runner/career_emu/outputs'
    directories = {p.parent for pattern in ('run_manifest.json', 'score_report.json', 'checkpoint.json')
                   for p in outputs.rglob(pattern)}
    lines = ['# 测试历史', '', '本表从本地证据生成，不调用模型。历史缺失信息不使用当前配置补填。', '',
             '| 运行目录 / 详情 | 量化分 | 等级 | 结束原因 |',
             '| --- | --- | --- | --- |']
    for directory in sorted(directories, reverse=True):
        write_run_notes(directory)
        report = read_json(directory / 'score_report.json')
        checkpoint = read_json(directory / 'checkpoint.json')
        score = report.get('ending_score') or checkpoint.get('ending_score') or {}
        relative = directory.relative_to(root).as_posix()
        reason = str(report.get('termination_reason') or checkpoint.get('termination_reason') or '无已记录异常')
        reason = reason.replace('|', '/').replace('\n', ' ')
        lines.append(f'| [{directory.relative_to(outputs).as_posix()}](../{relative}/RUN_NOTES.md) | '
                     f'{score.get("quantitative_score", "未取得终局")} | {score.get("grade", "—")} | {reason} |')
    lines += ['', '这些文件保存在本机，关闭网页或重启不会主动清除。磁盘损坏或误删仍会造成丢失。',
              '备份方法见 [本地保存说明](LOCAL_RECORDS.md)。', '']
    docs = root / 'docs'
    docs.mkdir(exist_ok=True)
    (docs / 'TEST_HISTORY.md').write_text('\n'.join(lines), encoding='utf-8')
    return len(directories)
