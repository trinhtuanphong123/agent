"""Phần dùng chung cho Lab 4.

- Nạp `llm.py` (thư mục cha) và `Pacer` của Lab 3 (giữ token/phút dưới mức Free Tier).
- `call()`: gửi một request có tools, trả về (message của model, usage).
- `tool_calls()`: đọc các lời gọi tool trong message, kèm args đã parse.
- Model giả cho Lab 4: khi `LLM_PROVIDER=mock`, thay model giả của `llm.py` (vốn viết cho Lab 1)
  bằng một kịch bản biết dùng tool_search / call_tool / execute, để chạy thử đường ống miễn phí.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import llm  # noqa: E402
from llm import Run, normalize_usage, message_text, clean_message  # noqa: E402,F401
from lab3_experiments.common import Pacer, save_json, one_line  # noqa: E402,F401
import world  # noqa: E402


def estimate(messages: list[dict], tools: list[dict] | None = None) -> int:
    return (len(json.dumps(messages, ensure_ascii=False)) + len(json.dumps(tools or [], ensure_ascii=False))) // 4


def call(run: Run, messages: list[dict], pacer: Pacer, tools: list[dict] | None = None,
         max_tokens: int = 1500, **extra) -> tuple[dict, dict]:
    est = estimate(messages, tools)
    pacer.wait(est)
    resp = run.chat(messages, tools=tools, max_tokens=max_tokens, **extra)
    usage = normalize_usage(resp.get("usage"))
    pacer.record(usage["prompt_tokens"] or est, est)
    return resp["choices"][0]["message"], usage


def tool_calls(msg: dict) -> list[tuple[str, str, dict | None]]:
    """[(id, tên, args)] ; args = None nếu model gửi JSON hỏng."""
    out = []
    for tc in msg.get("tool_calls") or []:
        raw = tc["function"].get("arguments") or "{}"
        try:
            args = json.loads(raw) if isinstance(raw, str) else raw
        except json.JSONDecodeError:
            args = None
        out.append((tc.get("id") or "", tc["function"]["name"], args))
    return out


def tool_result(call_id: str, name: str, content) -> dict:
    text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
    return {"role": "tool", "tool_call_id": call_id, "name": name, "content": text}


def tokens_table(rows: list[dict], cols: list[tuple[str, str]]) -> str:
    """In bảng markdown gọn từ list dict."""
    head = "| " + " | ".join(h for h, _ in cols) + " |"
    sep = "|" + "|".join("---" for _ in cols) + "|"
    body = ["| " + " | ".join(str(r.get(k, "")) for _, k in cols) + " |" for r in rows]
    return "\n".join([head, sep, *body])


# ======================================================================== model giả

MOCK_SCRIPT = '''import asyncio

async def inspect(service):
    deploy = await gitlab.last_successful_deploy(
        project_id=service.project_id, environment="production", before=service.error_started_at)
    return (service.name, deploy.sha if deploy else None)

services = await metrics.top_errors(minutes=30, limit=5)
results = await asyncio.gather(*(inspect(s) for s in services), return_exceptions=True)
for service, result in zip(services, results):
    if isinstance(result, Exception):
        print(service.name, "lookup failed")
    else:
        print(*result)
'''


def _fill_args(schema: dict) -> dict:
    out = {}
    for k in schema.get("required", []):
        spec = schema["properties"][k]
        if "enum" in spec:
            out[k] = spec["enum"][0]
        elif spec["type"] == "integer":
            out[k] = 42 if "project" in k else 30
        elif spec["type"] == "boolean":
            out[k] = False
        elif spec["type"] == "object":
            out[k] = {}
        elif "ISO 8601" in spec.get("description", ""):
            out[k] = world.t("14:07")
        else:
            out[k] = "production" if k == "environment" else "payment"
    return out


def _mock_call(name: str, args: dict, n: int) -> dict:
    return {"id": f"mock_{n}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}


def _mock_lab4(body: dict) -> dict:
    msgs = body["messages"]
    names = [t["function"]["name"] for t in body.get("tools", [])]
    done = [(tc["function"]["name"], json.loads(tc["function"]["arguments"] or "{}"))
            for m in msgs for tc in (m.get("tool_calls") or [])]
    last = msgs[-1]
    last_tool = last.get("content", "") if last.get("role") == "tool" else ""
    user = next((m["content"] for m in reversed(msgs) if m["role"] == "user"), "")
    calls: list[dict] = []
    text = None

    if "execute" in names:
        if not done:
            calls = [_mock_call("execute", {"code": MOCK_SCRIPT}, 1)]
        else:
            text = "(mock) " + last_tool.replace("\n", "; ")
    elif "tool_search" in names:
        n_search = sum(1 for n, _ in done if n == "tool_search")
        if done and done[-1][0] != "tool_search":   # vừa gọi tool thật
            text = "(mock) Đã gọi tool, xong."
        elif last_tool.startswith("{") and '"parameters"' in last_tool:   # vừa nhận schema
            card = json.loads(last_tool)
            args = _fill_args(card["parameters"])
            if "call_tool" in names:
                calls = [_mock_call("call_tool", {"name": card["name"], "args": args}, len(done) + 1)]
            elif world.exposed(card["name"]) in names:
                calls = [_mock_call(world.exposed(card["name"]), args, len(done) + 1)]
        elif last_tool and n_search < 3:
            m = re.search(r"^([a-z0-9_]+\.[a-z0-9_]+) - ", last_tool, re.M)
            if m:
                calls = [_mock_call("tool_search", {"query": m.group(1)}, len(done) + 1)]
            else:
                calls = [_mock_call("tool_search", {"query": "feature flag audit"}, len(done) + 1)]
        elif not done:
            calls = [_mock_call("tool_search", {"query": user[:60]}, 1)]
        if not calls and text is None:
            text = "(mock) Mình chưa xác minh được điều này."
    elif names:
        if "metrics__top_errors" in names:   # Thí nghiệm 3, chế độ tools
            if not done:
                calls = [_mock_call("metrics__top_errors", {"minutes": 30, "limit": 5}, 1)]
            elif len(done) == 1:
                rows = json.loads(last_tool)
                calls = [_mock_call("gitlab__last_successful_deploy",
                                    {"project_id": r["project_id"], "environment": "production",
                                     "before": r["error_started_at"]}, i + 2) for i, r in enumerate(rows)]
            else:
                outs = [m["content"] for m in msgs if m.get("role") == "tool"][1:]
                text = "(mock)\n" + "\n".join(o[:80] for o in outs)
        else:   # Thí nghiệm 1: chọn tool bằng BM25 trong đúng các tool được đưa
            pool = [world.canonical(n) for n in names]
            best = world.BM25(pool).search(user, 1)
            pick = world.exposed(best[0][0]) if best else names[0]
            calls = [_mock_call(pick, {}, 1)]

    msg = {"role": "assistant", "content": text or ""}
    if calls:
        msg["tool_calls"] = calls
    size = len(json.dumps(msgs, ensure_ascii=False)) + len(json.dumps(body.get("tools", [])))
    return {"id": "mock", "model": "mock",
            "choices": [{"index": 0, "message": msg, "finish_reason": "tool_calls" if calls else "stop"}],
            "usage": {"prompt_tokens": size // 4, "completion_tokens": 30}}


llm._mock_reply = _mock_lab4
