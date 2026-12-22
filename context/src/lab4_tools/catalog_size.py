"""Thí nghiệm 1 (Level 0): nhét hết tool vào thì tốn bao nhiêu, và model có chọn khó hơn không?

Hai chế độ:

  tokens   Đo prompt_tokens thật khi model "thấy" N tool ở bốn mức (bảng trong bài):
             none   không có tool nào (mốc so sánh)
             names  chỉ tên, ghi trong system prompt
             brief  tên + mô tả, ghi trong system prompt
             full   định nghĩa đầy đủ (tên, mô tả, schema) trong tools[]
           Mỗi ô là một request rất nhỏ ("Reply OK"), nên gần như toàn bộ prompt_tokens là phần tool.

  choose   Đưa N tool đầy đủ vào tools[], hỏi 4 câu của sự cố thanh toán, chấm tool đầu tiên model gọi:
             đúng        tool đáp án
             chấp nhận   tool khác cũng làm được (ví dụ PromQL thô thay cho tool lỗi theo service)
             sai-stack   tool của đội nhưng sai việc (loki.tail_logs thay cho loki.query_logs)
             sai-ngoài   tool của integration đội không dùng (datadog, cloudwatch, github...)
             không gọi   model trả lời bằng chữ
           Tập N tool luôn chứa các tool đáp án; phần còn lại rút ngẫu nhiên (seed cố định) từ catalog
           1.000 tool, nên N càng lớn càng có nhiều tool trùng chữ "logs", "errors", "deployments".

    python lab4_tools/catalog_size.py tokens                      # N = 50, 200, 500
    python lab4_tools/catalog_size.py choose                      # N = 10, 50, 200, 500
    python lab4_tools/catalog_size.py choose --sizes 10,500 --trials 3
"""
from __future__ import annotations

import argparse
import random

from common import Pacer, Run, call, save_json, tool_calls, tokens_table, world

SYSTEM = (world.STACK + " Time zone +07:00; now is 2026-12-19 14:30. "
          "The payment service is GitLab project 42.")

QUESTIONS = [
    {"id": "errors", "q": "Customers have been reporting failed payments for a while. "
                          "Which services are returning HTTP errors in the last 30 minutes?",
     "gold": ["metrics.http_errors_by_service"], "accept": ["metrics.top_errors", "metrics.query_range"]},
    {"id": "logs", "q": "Show me the error logs of the payment service since 14:00 today.",
     "gold": ["loki.query_logs"], "accept": ["k8s.get_pod_logs"]},
    {"id": "deploys", "q": "Did anyone deploy the payment service to production before 14:07 today?",
     "gold": ["gitlab.list_deployments"], "accept": ["gitlab.last_successful_deploy"]},
    {"id": "pods", "q": "Did any payment pods restart in the last hour?",
     "gold": ["k8s.list_pod_events"], "accept": ["k8s.list_pods"]},
]
CORE = sorted({n for q in QUESTIONS for n in q["gold"] + q["accept"]})
OURS = ("metrics.", "loki.", "gitlab.", "k8s.")


def subset(n: int, seed: int) -> list[str]:
    """N tool: luôn có CORE, phần còn lại rút ngẫu nhiên, rồi xáo thứ tự."""
    rng = random.Random(seed * 7919 + n)
    others = [x for x in world.permitted() if x not in CORE]
    picked = CORE[:n] + rng.sample(others, max(0, n - len(CORE)))
    rng.shuffle(picked)
    return picked


def grade(name: str | None, q: dict) -> str:
    if name is None:
        return "không gọi"
    if name in q["gold"]:
        return "đúng"
    if name in q["accept"]:
        return "chấp nhận"
    return "sai-stack" if name.startswith(OURS) else "sai-ngoài"


# ------------------------------------------------------------------ tokens

def run_tokens(sizes: list[int], seed: int, pacer: Pacer) -> None:
    run = Run("lab4-tokens")
    print(f"Run: {run.dir.name}")
    user = {"role": "user", "content": "Reply with the single word OK."}
    rows = []

    def measure(form: str, n: int, names: list[str]) -> dict:
        tools = None
        system = SYSTEM
        if form == "names":
            system += "\n\nAvailable tools:\n" + "\n".join(names)
        elif form == "brief":
            system += "\n\nAvailable tools:\n" + "\n".join(world.brief_line(x) for x in names)
        elif form == "full":
            tools = [world.as_function(x) for x in names]
        msgs = [{"role": "system", "content": system}, user]
        try:
            _, u = call(run, msgs, pacer, tools=tools, max_tokens=50)
            r = {"form": form, "n": n, "prompt": u["prompt_tokens"], "err": ""}
        except Exception as e:  # noqa: BLE001
            r = {"form": form, "n": n, "prompt": None, "err": str(e)[:160]}
        print(f"  {form:5} N={n:<4} prompt={r['prompt']}  {r['err']}", flush=True)
        return r

    base = measure("none", 0, [])
    rows.append(base)
    for n in sizes:
        names = subset(n, seed)
        for form in ("names", "brief", "full"):
            rows.append(measure(form, n, names))
    b = base["prompt"] or 0
    for r in rows:
        if r["prompt"] and r["n"]:
            r["per_tool"] = round((r["prompt"] - b) / r["n"], 1)
            r["x1000"] = f"{round((r['prompt'] - b) / r['n'] * 1000):,}"
        else:
            r["per_tool"] = r["x1000"] = "-" if r["n"] else ""
    save_json(run, "results.json", {"mode": "tokens", "sizes": sizes, "rows": rows})
    print()
    print(tokens_table(rows, [("Mức", "form"), ("N", "n"), ("prompt", "prompt"),
                              ("token/tool", "per_tool"), ("quy ra 1.000 tool", "x1000"), ("lỗi", "err")]))
    print("\ntoken/tool = (prompt - prompt của mức none) / N. Cột cuối nhân lên 1.000 tool để so với bảng của bài "
          "(250K / 50K / 10K).")


# ------------------------------------------------------------------ choose

def run_choose(sizes: list[int], trials: int, seed: int, pacer: Pacer) -> None:
    run = Run("lab4-choose")
    print(f"Run: {run.dir.name}")
    instr = " Start by calling exactly one tool that best answers the question. Do not answer in text."
    results = []
    for n in sizes:
        names = subset(n, seed)
        tools = [world.as_function(x) for x in names]
        broken = False
        for q in QUESTIONS:
            for k in range(trials):
                if broken:
                    break
                msgs = [{"role": "system", "content": SYSTEM + instr}, {"role": "user", "content": q["q"]}]
                try:
                    msg, u = call(run, msgs, pacer, tools=tools, max_tokens=400)
                except Exception as e:  # noqa: BLE001
                    print(f"  N={n}: LỖI {str(e)[:200]}")
                    results.append({"n": n, "q": q["id"], "trial": k + 1, "verdict": "lỗi API",
                                    "picked": "", "prompt": None, "err": str(e)[:300]})
                    broken = True
                    break
                calls = tool_calls(msg)
                picked = world.canonical(calls[0][1]) if calls else None
                v = grade(picked, q)
                results.append({"n": n, "q": q["id"], "trial": k + 1, "verdict": v, "picked": picked or "",
                                "args": calls[0][2] if calls else None, "n_calls": len(calls),
                                "prompt": u["prompt_tokens"], "turn": run.turn})
                print(f"  N={n:<4} {q['id']:8} #{k + 1}  {v:10} {picked or '(chữ)'}  prompt={u['prompt_tokens']:,}",
                      flush=True)
    save_json(run, "results.json", {"mode": "choose", "sizes": sizes, "trials": trials, "seed": seed,
                                    "core": CORE, "results": results})
    print()
    summary = []
    for n in sizes:
        rs = [r for r in results if r["n"] == n]
        ok = sum(r["verdict"] == "đúng" for r in rs)
        acc = sum(r["verdict"] == "chấp nhận" for r in rs)
        prompts = [r["prompt"] for r in rs if r["prompt"]]
        wrong = sorted({r["picked"] for r in rs if r["verdict"].startswith("sai")})
        summary.append({"n": n, "ok": f"{ok}/{len(rs)}", "acc": acc,
                        "prompt": f"{sum(prompts) // len(prompts):,}" if prompts else "-",
                        "wrong": ", ".join(wrong) or "-"})
    print(tokens_table(summary, [("N tool", "n"), ("đúng", "ok"), ("chấp nhận", "acc"),
                                 ("prompt trung bình", "prompt"), ("tool sai đã chọn", "wrong")]))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["tokens", "choose"])
    ap.add_argument("--sizes", default=None, help="danh sách N, ví dụ 10,50,200,500")
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--tpm", type=int, default=200_000)
    a = ap.parse_args()
    default = "50,200,500" if a.mode == "tokens" else "10,50,200,500"
    sizes = [int(x) for x in (a.sizes or default).split(",")]
    pacer = Pacer(a.tpm)
    if a.mode == "tokens":
        run_tokens(sizes, a.seed, pacer)
    else:
        run_choose(sizes, a.trials, a.seed, pacer)


if __name__ == "__main__":
    main()
