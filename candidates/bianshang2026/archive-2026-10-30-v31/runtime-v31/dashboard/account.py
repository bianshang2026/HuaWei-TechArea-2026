"""Read-only OpenRouter billing queries and deduplicated local token records."""

import asyncio
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import time
from urllib.parse import urlparse

import httpx


def number(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def local_usage(root):
    """Session totals, not billing and not attributable to the current key."""
    base = Path(root) / ".career_sim_runner/career_emu/outputs"
    sessions = {}
    for pattern in ("score_report.json", "checkpoint.json"):
        for path in base.rglob(pattern):
            try:
                value = json.loads(path.read_text(encoding="utf-8"))
                usage = value.get("token_usage") or value.get("usage") or {}
                total = number(usage.get("total_tokens"))
                if total is None or total < 0:
                    continue
                sid = (
                    value.get("session_id")
                    or value.get("drive_session_id")
                    or str(path.parent)
                )
                previous = sessions.get(sid)
                if previous is None or total > previous["total_tokens"]:
                    sessions[sid] = {
                        key: max(0, int(number(usage.get(key)) or 0))
                        for key in (
                            "total_tokens",
                            "input_tokens",
                            "output_tokens",
                            "cache_tokens",
                        )
                    }
            except (OSError, ValueError, TypeError, AttributeError):
                continue
    return {
        "sessions": len(sessions),
        **{
            key: sum(s[key] for s in sessions.values())
            for key in ("total_tokens", "input_tokens", "output_tokens", "cache_tokens")
        },
        "scope": "本项目历史会话，含旧配置；按会话去重，不是当前Key账单或剩余Token。",
    }


async def query_openrouter(values, transport=None):
    base = urlparse(values.get("API_BASE", ""))
    try:
        port = base.port
    except ValueError:
        port = -1
    if (
        base.scheme != "https"
        or base.hostname != "openrouter.ai"
        or base.username
        or base.password
        or port not in (None, 443)
    ):
        return {
            "status": "unsupported",
            "message": "当前服务商尚未接入官方余额查询；不会向其他地址发送密钥。",
            "key": None,
            "account": None,
        }
    key = values.get("API_KEY", "")
    if not key:
        return {
            "status": "not_configured",
            "message": "请先保存API Key。",
            "key": None,
            "account": None,
        }

    async with httpx.AsyncClient(
        transport=transport, timeout=8, follow_redirects=False
    ) as client:

        async def get(path):
            try:
                response = await client.get(
                    "https://openrouter.ai/api/v1/" + path,
                    headers={"Authorization": "Bearer " + key},
                )
                if response.status_code != 200:
                    return {
                        "status": {
                            401: "unauthorized",
                            403: "forbidden",
                            429: "rate_limited",
                        }.get(response.status_code, "unavailable")
                    }
                body = response.json()
                data = body.get("data") if isinstance(body, dict) else None
                return (
                    {"status": "ok", "data": data}
                    if isinstance(data, dict)
                    else {"status": "invalid_response"}
                )
            except httpx.TimeoutException:
                return {"status": "timeout"}
            except (httpx.HTTPError, ValueError, TypeError):
                # Never echo response bodies, authorization headers or exception strings.
                return {"status": "unavailable"}

        k, a = await asyncio.gather(get("key"), get("credits"))
    out = {
        "provider": "OpenRouter",
        "currency": "USD",
        "key": None,
        "account": None,
        "key_status": k["status"],
        "account_status": a["status"],
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "model_calls": 0,
    }
    if k["status"] == "ok":
        data = k["data"]
        out["key"] = {
            field: number(data.get(field))
            for field in (
                "limit",
                "limit_remaining",
                "usage",
                "usage_daily",
                "usage_weekly",
                "usage_monthly",
                "byok_usage",
                "byok_usage_daily",
                "byok_usage_weekly",
                "byok_usage_monthly",
            )
        }
        out["key"]["limit_reset"] = (
            data.get("limit_reset")
            if data.get("limit_reset") in ("daily", "weekly", "monthly")
            else None
        )
        out["key"]["include_byok_in_limit"] = (
            data.get("include_byok_in_limit")
            if type(data.get("include_byok_in_limit")) is bool
            else None
        )
    if a["status"] == "ok":
        credits, used = (
            number(a["data"].get("total_credits")),
            number(a["data"].get("total_usage")),
        )
        out["account"] = {
            "total_credits": credits,
            "total_usage": used,
            "remaining": credits - used
            if credits is not None and used is not None
            else None,
        }
    out["status"] = (
        "ok"
        if out["key"] is not None and out["account"] is not None
        else "partial"
        if out["key"] is not None or out["account"] is not None
        else "unavailable"
    )
    out["message"] = (
        "当前Key认证失败，请检查配置。"
        if k["status"] == "unauthorized"
        else "未能取得余额，请稍后刷新。"
        if out["status"] == "unavailable"
        else "账户总额查询需要权限；当前Key信息单独显示。"
        if a["status"] in ("unauthorized", "forbidden")
        else "金额由服务商实时返回；剩余额度不是固定Token配额。"
    )
    return out


class AccountMonitor:
    def __init__(self):
        self.lock = asyncio.Lock()
        self.identity = None
        self.result = None
        self.at = 0
        self.local_at = 0
        self.local = None

    @staticmethod
    def fingerprint(values):
        return hashlib.sha256(
            (values.get("API_BASE", "") + "\0" + values.get("API_KEY", "")).encode()
        ).hexdigest()

    def snapshot(self, values, root):
        if self.local is None or time.monotonic() - self.local_at > 20:
            self.local = local_usage(root)
            self.local_at = time.monotonic()
        identity = self.fingerprint(values)
        remote = self.result if identity == self.identity else None
        return {
            **(remote or {"status": "not_queried", "key": None, "account": None}),
            "local_usage": self.local,
            "minimum_refresh_seconds": 60,
        }

    async def refresh(self, values, root):
        async with self.lock:
            identity = self.fingerprint(values)
            if (
                identity != self.identity
                or self.result is None
                or time.monotonic() - self.at >= 60
            ):
                self.result = await query_openrouter(values)
                self.identity, self.at = identity, time.monotonic()
            return await asyncio.to_thread(self.snapshot, values, root)
