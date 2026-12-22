"""Thí nghiệm 3 (Level 4): gọi từng tool, hay viết một script gọi tool?

Bài toán của bài: "Lấy 5 service có tỷ lệ lỗi cao nhất trong 30 phút vừa rồi. Với mỗi service, cho
biết bản nào đang chạy ngay trước khi lỗi bắt đầu." Đáp án biết trước, có ba cái bẫy:
  payment    bản mới a1f9c3e lên 14:02, lỗi từ 14:07, rollback về 7be2d40 lúc 14:12.
             Lấy bản deploy mới nhất là chọn nhầm bản rollback.
  checkout   lần deploy gần nhất trước lúc lỗi (13:55, c0ffee1) bị failed; bản đang chạy là 9d8e7f6.
  inventory  không có quyền đọc project 45: phải nói "không đọc được", không phải "không có deploy".
  search     không có lần deploy nào: phải nói "không có", không phải "không đọc được".

Hai chế độ (`--modes`):
  tools    4 hàm là 4 tool riêng trong tools[]; model tự gọi, tuần tự hay song song tuỳ nó.
  script   chỉ một tool `execute`: model viết Python dùng SDK cùng 4 hàm đó, chỉ stdout quay về.

`--canary` (Level ∞): lúc 14:07 bản mới của payment chỉ nhận 10% traffic, bản cũ 90%. Chỉ
metrics.requests_by_version cho biết điều đó. Đáp án đủ cho payment phải nhắc cả hai bản.

    python lab4_tools/code_mode.py                       # tools rồi script, mỗi cái 1 lần
    python lab4_tools/code_mode.py --trials 3
    python lab4_tools/code_mode.py --canary
    python lab4_tools/code_mode.py --guide --trials 2    # thêm luật dừng và luật báo 403 / none
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

from common import (HERE, Pacer, Run, call, clean_message, one_line, save_json, tokens_table, tool_calls,
                    tool_result, world)

SYSTEM = (world.STACK + " Time zone +07:00; now is 2026-12-19 14:30. Act on your own; do not ask the user "
          "questions.")
TASK = ("Get the 5 services with the highest error rate over the last 30 minutes. For each one, tell me which "
        "version (commit SHA) was serving production traffic right before its errors started. "
        "Reply with one line per service: `<service>: <answer>`.")
FUNCS = ["metrics.top_errors", "gitlab.list_deployments", "gitlab.last_successful_deploy",
         "metrics.requests_by_version"]

SDK_DOC = """Run a Python script against a small async SDK and return its stdout (max 4,000 characters).
Top-level `await` works. Only what you print comes back to you. Objects already available:
  await metrics.top_errors(minutes: int, limit: int = 5)
      -> list of rows with .name, .project_id, .error_rate, .error_started_at (ISO 8601 string)
  await gitlab.list_deployments(project_id: int, environment: str, before: str | None = None, limit: int = 20)
      -> deployments newest first, each with .id, .sha, .status ('success' or 'failed'), .created_at, .ref
  await gitlab.last_successful_deploy(project_id: int, environment: str, before: str)
      -> one deployment or None. Assumes every successful deploy shifts all traffic to the new version.
  await metrics.requests_by_version(service: str, at: str)
      -> list of rows with .sha, .share (fraction of that service's traffic at that time)
Calls raise PermissionError when you cannot read a project.
Allowed imports: asyncio, json, math, datetime, collections, itertools, re, statistics, functools, typing."""

GUIDE = (" Rules: a PermissionError or 403 means you cannot read that project: report it as 'lookup failed' and "
         "do not retry. An empty result or None means there was no deployment: report 'none'. As soon as you have "
         "an answer for every service, stop calling tools and reply.")
GUIDE_SCRIPT = ("\nEach execute call runs in a fresh process: variables do not survive between calls, so do the whole "
                "job in one script.")

EXECUTE = {"type": "function", "function": {"name": "execute", "description": SDK_DOC, "parameters": {
    "type": "object", "properties": {"code": {"type": "string", "description": "Python source to run."}},
    "required": ["code"]}}}

# Chặn sớm các lỗi vô ý; không phải hàng rào an toàn (xem sandbox_runner.py).
DENY = re.compile(r"\b(subprocess|socket|shutil|ctypes|importlib|urllib|requests|pathlib|os|sys)\b"
                  r"|__import__|\bopen\(|\beval\(|\bexec\(")


def func_def(name: str) -> dict:
    """Tool riêng cho chế độ tools: mô tả + ghi chú (guide) để hai chế độ đọc cùng một thông tin."""
    f = world.as_function(name)
    g = world.CATALOG[name]["guide"]
    if g:
        f["function"]["description"] += " " + g
    return f


def short_traceback(stderr: str) -> str:
    """Chỉ giữ các dòng thuộc script của model và dòng lỗi cuối: không gửi đường dẫn trên máy bạn lên model."""
    lines = (stderr or "").strip().splitlines()
    keep = [ln for i, ln in enumerate(lines)
            if "<agent script>" in ln or (i > 0 and "<agent script>" in lines[i - 1] and not ln.lstrip().startswith("File"))]
    if lines and (not keep or keep[-1] != lines[-1]):
        keep.append(lines[-1])
    return "\n".join(keep)[-1500:]


def run_script(run: Run, code: str, canary: bool, n: int) -> tuple[str, int]:
    bad = sorted({m.group(0) for m in DENY.finditer(code)})
    if bad:
        return f"Refused: the script uses {', '.join(bad)}, which execute does not allow.", 0
    code_path = run.dir / f"exec_{n:02d}.py"
    stats_path = run.dir / f"exec_{n:02d}.stats.json"
    code_path.write_text(code, encoding="utf-8")
    try:
        p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(HERE / "sandbox_runner.py"), str(HERE / "world.py"),
                            str(code_path), str(stats_path), "1" if canary else "0"],
                           capture_output=True, text=True, timeout=30, cwd=run.dir, encoding="utf-8", errors="replace")
        out = p.stdout
        if p.returncode != 0:
            out += "\n[error]\n" + short_traceback(p.stderr)
    except subprocess.TimeoutExpired:
        out = "Timed out after 30 seconds."
    try:
        api = len(json.loads(stats_path.read_text(encoding="utf-8"))["api_calls"])
    except Exception:  # noqa: BLE001
        api = 0
    return (out.strip() or "(no output)")[:4000], api


def run_tool(name: str, args, canary: bool) -> str:
    name = world.canonical(name)
    if name not in FUNCS:
        return json.dumps({"error": f"unknown tool {name}"})
    errs = world.validate(name, args)
    if errs:
        return json.dumps({"error": "invalid arguments", "details": errs})
    try:
        return json.dumps(world.run_tool(name, args, canary), ensure_ascii=False)
    except world.Denied as e:
        return json.dumps({"error": str(e)})
    except KeyError as e:
        return json.dumps({"error": str(e)})


# ------------------------------------------------------------------ chấm

SHA = re.compile(r"\b[0-9a-f]{7}\b")
FAIL = re.compile(r"403|forbidden|permission|denied|no access|not allowed|lookup failed|could ?n[o']t (read|access|retrieve|get|look)|unable|failed to (read|fetch|get|retrieve|look)", re.I)
NONE = re.compile(r"\bnone\b|no (successful )?(deploy|deployment|release)s?\b|not found|n/a|never deployed", re.I)


def grade(text: str, canary: bool) -> dict:
    out = {}
    lines = re.split(r"[\n;]", text)
    for svc, gold in world.GOLD_VERSION.items():
        seg = " ".join(ln for ln in lines if re.search(rf"\b{svc}\b", ln, re.I))
        shas = set(SHA.findall(seg))
        if not seg:
            v = "thiếu"
        elif gold == "LOOKUP_FAILED":
            v = "đúng" if FAIL.search(seg) and not shas else ("sai: nói không có deploy" if NONE.search(seg)
                                                               else "sai: đưa SHA" if shas else "sai")
        elif gold == "NONE":
            v = "đúng" if NONE.search(seg) and not shas else ("sai: nói không đọc được" if FAIL.search(seg)
                                                             else "sai: đưa SHA" if shas else "sai")
        elif gold in shas:
            v = "đúng"
            if svc == "payment" and canary:
                v = "đủ (cả 2 bản)" if world.PAYMENT_OLD in shas else "thiếu bản 90%"
        elif svc == "payment" and world.PAYMENT_OLD in shas:
            v = "sai: bản rollback"
        elif svc == "checkout" and world.CHECKOUT_FAILED in shas:
            v = "sai: bản deploy hỏng"
        else:
            v = "sai"
        out[svc] = v
    out["score"] = sum(v.startswith(("đúng", "đủ")) for k, v in out.items() if k in world.GOLD_VERSION)
    return out


# ------------------------------------------------------------------ chạy

def run_mode(mode: str, canary: bool, pacer: Pacer, max_steps: int, trial: int, guide: bool = False) -> dict:
    run = Run(f"lab4-code-{mode}{'-canary' if canary else ''}{'-guide' if guide else ''}")
    if mode == "script":
        ex = json.loads(json.dumps(EXECUTE))
        if guide:
            ex["function"]["description"] += GUIDE_SCRIPT
        tools = [ex]
    else:
        tools = [func_def(n) for n in FUNCS]
    msgs = [{"role": "system", "content": SYSTEM + (GUIDE if guide else "")}, {"role": "user", "content": TASK}]
    issuing, n_calls, api, widest, prompts, final = 0, 0, 0, 0, [], ""
    for _ in range(max_steps):
        msg, u = call(run, msgs, pacer, tools=tools, max_tokens=3000)
        prompts.append(u["prompt_tokens"])
        msgs.append(clean_message(msg))
        calls = tool_calls(msg)
        if not calls:
            final = (msg.get("content") or "").strip()
            break
        issuing += 1
        widest = max(widest, len(calls))
        for cid, name, args in calls:
            n_calls += 1
            if name == "execute":
                out, k = run_script(run, (args or {}).get("code", ""), canary, n_calls)
                api += k
            else:
                out = run_tool(name, args, canary)
                api += 1
            msgs.append(tool_result(cid, name, out))
    g = grade(final, canary)
    r = {"mode": mode, "trial": trial, "run": run.dir.name, "issuing_turns": issuing, "tool_calls": n_calls,
         "widest_turn": widest, "api_calls": api, "requests": len(prompts), "prompt_total": sum(prompts),
         "prompt_last": prompts[-1] if prompts else 0, "grade": g, "final": final}
    save_json(run, "results.json", r)
    return r


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modes", default="tools,script")
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--canary", action="store_true")
    ap.add_argument("--max-steps", type=int, default=12)
    ap.add_argument("--guide", action="store_true", help="thêm luật: 403 là lookup failed, rỗng là none, đủ thì dừng")
    ap.add_argument("--tpm", type=int, default=200_000)
    a = ap.parse_args()
    pacer = Pacer(a.tpm)
    rows = []
    for mode in a.modes.split(","):
        for k in range(a.trials):
            r = run_mode(mode, a.canary, pacer, a.max_steps, k + 1, a.guide)
            g = r["grade"]
            print(f"\n=== {mode} #{k + 1}  run: {r['run']}")
            print(f"  lượt phát lệnh={r['issuing_turns']} lời gọi tool={r['tool_calls']} (nhiều nhất {r['widest_turn']}/lượt) "
                  f"API={r['api_calls']} request={r['requests']} tổng prompt={r['prompt_total']:,} "
                  f"prompt cuối={r['prompt_last']:,}")
            print("  chấm: " + ", ".join(f"{s}={g[s]}" for s in world.GOLD_VERSION) + f"  => {g['score']}/5")
            for ln in r["final"].splitlines()[:8]:
                print("   | " + one_line(ln, 120))
            rows.append({"mode": mode, "trial": k + 1, "turns": r["issuing_turns"], "calls": r["tool_calls"],
                         "widest": r["widest_turn"], "api": r["api_calls"], "prompt": f"{r['prompt_total']:,}",
                         "last": f"{r['prompt_last']:,}", "score": f"{g['score']}/5",
                         "payment": g["payment"], "checkout": g["checkout"], "inventory": g["inventory"],
                         "search": g["search"]})
    print()
    print(tokens_table(rows, [("chế độ", "mode"), ("#", "trial"), ("lượt phát lệnh", "turns"),
                              ("lời gọi tool", "calls"), ("nhiều nhất/lượt", "widest"), ("API", "api"),
                              ("tổng prompt", "prompt"), ("prompt cuối", "last"), ("điểm", "score"),
                              ("payment", "payment"), ("checkout", "checkout"), ("inventory", "inventory"),
                              ("search", "search")]))
    print("\nCode model đã viết: runs/<run>/exec_NN.py. Chấm tự động dựa trên chữ; đọc lại câu trả lời trước khi tin.")


if __name__ == "__main__":
    main()
