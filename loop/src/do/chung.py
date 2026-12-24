"""Phần chung của bước 3: gọi model, tính tiền, tìm kết quả bước 2."""
import json
import os
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "triage"))
from chay import GIA, RUNS_DIR, Pacer, Run, estimate_tokens, get_config, normalize_usage  # noqa: E402

PACER, KHOA = Pacer(int(os.environ.get("TPM", 200_000))), threading.Lock()


def goi(run, messages, tools):
    """-> (message, token, usd). Lỗi nhà cung cấp thì để nó nổ, dừng thí nghiệm."""
    est = estimate_tokens(messages) + 400
    with KHOA:
        PACER.wait(est)
    resp = run.chat(messages, tools=tools, max_tokens=2000)
    u = normalize_usage(resp.get("usage"))
    with KHOA:
        PACER.record(u["prompt_tokens"], est)
    a, b = GIA[get_config()["model"]]
    return (resp["choices"][0]["message"], u["prompt_tokens"] + u["completion_tokens"],
            u["prompt_tokens"] * a + u["completion_tokens"] * b)


def args_tool(msg, ten):
    for c in msg.get("tool_calls") or []:
        if c["function"]["name"] == ten:
            return json.loads(c["function"]["arguments"] or "{}")
    return None


def buoc2(ban, lo):
    """Lần chạy đủ 60 ca mới nhất của một bản ở bước 2."""
    for f in sorted(RUNS_DIR.glob(f"*-m2-{ban}-{lo}-tong.json"), reverse=True):
        ds = json.loads(f.read_text(encoding="utf-8"))
        if len(ds) == 60:
            return ds
    raise SystemExit(f"không thấy kết quả {ban} {lo}")


def ghi(ten, data):
    from datetime import datetime
    (RUNS_DIR / f"{datetime.now():%Y%m%d-%H%M%S}-m2-do-{ten}.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
