"""Chạy một script do model viết (tool `execute` của Thí nghiệm 3), trong một tiến trình riêng.

    python -I sandbox_runner.py <world.py> <script.py> <stats.json> <canary 0|1>

SDK nhỏ, bất đồng bộ, đọc dữ liệu giả của world.py:
    await metrics.top_errors(minutes, limit=5)
    await metrics.requests_by_version(service, at)
    await gitlab.list_deployments(project_id, environment, before=None, limit=20)
    await gitlab.last_successful_deploy(project_id, environment, before)
Không đọc được project thì ném PermissionError.

KHÔNG phải sandbox an toàn: chỉ chặn các lỗi vô ý (import ngoài danh sách, open, eval, exec).
Code chạy với quyền của bạn trên máy bạn; dữ liệu là giả và SDK không gọi mạng.
"""
import ast
import asyncio
import builtins
import importlib.util
import inspect
import json
import sys

world_path, code_path, stats_path, canary = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == "1"
spec = importlib.util.spec_from_file_location("lab4_world", world_path)
world = importlib.util.module_from_spec(spec)
spec.loader.exec_module(world)

calls = []


def _log(name, **kw):
    calls.append({"fn": name, "args": kw})


class _Metrics:
    async def top_errors(self, minutes=30, limit=5):
        _log("metrics.top_errors", minutes=minutes, limit=limit)
        return world.ns(world.top_errors(minutes, limit))

    async def requests_by_version(self, service, at):
        _log("metrics.requests_by_version", service=service, at=at)
        return world.ns(world.requests_by_version(service, at, canary))


class _Gitlab:
    async def list_deployments(self, project_id, environment="production", before=None, limit=20):
        _log("gitlab.list_deployments", project_id=project_id, environment=environment, before=before, limit=limit)
        try:
            return world.ns(world.list_deployments(project_id, environment, before, limit))
        except world.Denied as e:
            raise PermissionError(str(e)) from None

    async def last_successful_deploy(self, project_id, environment, before):
        _log("gitlab.last_successful_deploy", project_id=project_id, environment=environment, before=before)
        try:
            return world.ns(world.last_successful_deploy(project_id, environment, before))
        except world.Denied as e:
            raise PermissionError(str(e)) from None


ALLOWED = {"asyncio", "json", "math", "datetime", "collections", "itertools", "re", "statistics",
           "functools", "typing", "dataclasses"}
_real_import = builtins.__import__


def _guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
    if level or name.split(".")[0] not in ALLOWED:
        raise ImportError(f"import of {name!r} is not allowed in execute (allowed: {', '.join(sorted(ALLOWED))})")
    return _real_import(name, globals, locals, fromlist, level)


BLOCK = {"open", "eval", "exec", "compile", "input", "breakpoint", "exit", "quit", "help", "__import__"}
safe = {k: getattr(builtins, k) for k in dir(builtins) if k not in BLOCK}
safe["__import__"] = _guarded_import
g = {"__builtins__": safe, "__name__": "__agent__", "metrics": _Metrics(), "gitlab": _Gitlab(),
     "asyncio": asyncio}

try:
    with open(code_path, encoding="utf-8") as f:
        code = f.read()
    co = compile(code, "<agent script>", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    r = eval(co, g)  # noqa: S307 (code của model, xem cảnh báo ở đầu file)
    if inspect.iscoroutine(r):
        asyncio.run(r)
finally:
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump({"api_calls": calls}, f)
