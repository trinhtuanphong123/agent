"""Thí nghiệm 3: subagent làm tường lửa context.

50 báo cáo sự cố giả (mỗi file ~1K token, tổng ~55K token) và 5 câu hỏi có đáp án biết trước.
Ba cách trả lời:

  direct   cửa sổ chính đọc thẳng cả 50 file rồi trả lời
  generic  subagent (một lời gọi riêng) đọc 50 file, trả về <= 1 trang tóm tắt chung chung,
           KHÔNG biết câu hỏi; cửa sổ chính chỉ thấy bản tóm tắt + câu hỏi
  focused  như generic, nhưng subagent được giao việc rõ: biết các câu hỏi, được dặn giữ
           đúng con số, tên, mã sự cố

    python lab3_experiments/subagent.py                 # cả ba cách
    python lab3_experiments/subagent.py --modes direct,generic
    python lab3_experiments/subagent.py --files 80      # nhiều file hơn

Mỗi cách là một thư mục run riêng (lượt 1 = subagent, lượt 2 = cửa sổ chính; direct chỉ có 1 lượt).
Các file sinh ra được ghi vào lab3_experiments/data/incidents/ để bạn mở ra xem.
"""
from __future__ import annotations

import argparse
import random
import re
from collections import defaultdict

from common import HERE, PEOPLE, SERVICES, Pacer, Run, ask, chat_log_lines, one_line, save_json

CAUSES = ["an expired certificate", "a bad config push", "a full disk", "an upstream dependency outage",
          "a memory leak", "a DNS misconfiguration", "a race condition in the scheduler"]
SPECIAL_VERSION = "3.14.2"
SPECIAL_REGION = "ap-southeast-7"
DATA_DIR = HERE / "data" / "incidents"

MAIN_SYSTEM = "You are the main agent. Answer only from the material in this conversation."
ANSWER_FORMAT = ("Answer each question on its own line in the form 'N: answer'. "
                 "If the material does not contain the information, write 'N: unknown'.")
SUB_GENERIC = ("You are a subagent. Read all the incident reports below and return a summary for the main "
               "agent of at most one page (about 400 words).")
SUB_FOCUSED = ("You are a subagent. Read all the incident reports below. The main agent will have to answer "
               "the questions listed after the reports, and will see only what you return. Return at most one "
               "page (about 400 words) containing what it needs: keep exact numbers, names and incident IDs, "
               "show how totals were computed, and say so when something is not in the reports.")


def make_incidents(n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    special_v, special_r = rng.sample(range(n), 2)
    incs = []
    for i in range(n):
        inc = {
            "id": f"INC-{1001 + i}", "service": rng.choice(SERVICES), "lead": rng.choice(PEOPLE),
            "day": rng.randint(1, 90), "sev": rng.choices([1, 2, 3], weights=[2, 4, 4])[0],
            "downtime": rng.randint(4, 240), "cause": rng.choice(CAUSES),
            "version": SPECIAL_VERSION if i == special_v else
            f"{rng.randint(4, 9)}.{rng.randint(0, 30)}.{rng.randint(0, 60)}",
            "region": i == special_r,
        }
        timeline = chat_log_lines(rng, 36)
        if inc["region"]:
            timeline.insert(rng.randint(5, 30),
                            f"[Day {inc['day']:02d} 16:40] {inc['lead']}: Traffic for {inc['service']} is now "
                            f"being migrated to region {SPECIAL_REGION} while the primary recovers.")
        inc["text"] = "\n".join([
            f"# Incident report {inc['id']}",
            f"Service: {inc['service']}",
            f"Incident lead: {inc['lead']}",
            f"Opened: Day {inc['day']}",
            f"Severity: SEV{inc['sev']}",
            f"Customer-facing downtime: {inc['downtime']} minutes",
            "",
            "## Summary",
            f"Users of {inc['service']} saw errors and timeouts. After investigation the team traced the "
            f"problem to {inc['cause']}. The fix shipped in version {inc['version']} and was verified by "
            f"{rng.choice(PEOPLE)} the same day. Follow-up actions are tracked in OPS-{rng.randint(1000, 9999)}.",
            "",
            "## Timeline (team chat)",
            *timeline,
            "",
        ])
        incs.append(inc)
    # Bảo đảm hai chi tiết "kim" chỉ xuất hiện đúng một file (log ngẫu nhiên có thể vô tình sinh trùng).
    for needle in (f" {SPECIAL_VERSION} ", f" {SPECIAL_VERSION}.", SPECIAL_REGION):
        hits = [x["id"] for x in incs if needle in x["text"]]
        if len(hits) > 1:
            raise SystemExit(f"Dữ liệu sinh ra có '{needle.strip()}' ở {hits}; đổi --seed.")
    return incs


def questions_and_answers(incs: list[dict]) -> list[dict]:
    by_svc = defaultdict(int)
    for x in incs:
        by_svc[x["service"]] += x["downtime"]
    top = max(by_svc, key=by_svc.get)
    if sorted(by_svc.values())[-2] == by_svc[top]:
        raise SystemExit("Hai dịch vụ hoà nhau ở câu 1; đổi --seed.")
    cert = sum(x["cause"] == CAUSES[0] for x in incs)
    v_inc = next(x for x in incs if x["version"] == SPECIAL_VERSION)
    r_inc = next(x for x in incs if x["region"])
    sev1 = sum(x["downtime"] for x in incs if x["sev"] == 1)
    return [
        {"q": "Which service had the largest total customer-facing downtime across all its incidents, "
              "and how many minutes in total?", "expect": [top, str(by_svc[top])], "kind": "tổng hợp"},
        {"q": "How many incidents were caused by an expired certificate?", "expect": [str(cert)], "kind": "đếm"},
        {"q": f"Who was the incident lead of the incident whose fix shipped in version {SPECIAL_VERSION}?",
         "expect": [v_inc["lead"]], "kind": "chi tiết"},
        {"q": f"Which incident ID mentions migrating traffic to region {SPECIAL_REGION}?",
         "expect": [r_inc["id"]], "kind": "chi tiết"},
        {"q": "What is the total customer-facing downtime of all SEV1 incidents, in minutes?",
         "expect": [str(sev1)], "kind": "tổng hợp"},
    ]


def grade(answer: str, qa: list[dict]) -> list[bool]:
    lines = {}
    for ln in answer.splitlines():
        m = re.match(r"\s*\**\s*(\d+)\s*\**\s*[:.)]\s*(.*)", ln)
        if m and m.group(1) not in lines:
            lines[m.group(1)] = re.sub(r"(?<=\d)[,.](?=\d{3}\b)", "", m.group(2))
    marks = []
    for i, item in enumerate(qa, 1):
        line = lines.get(str(i), "")
        marks.append(all(re.search(rf"(?<![\w.-]){re.escape(e)}(?![\w-]|\.\d)", line, re.IGNORECASE)
                         for e in item["expect"]))
    return marks


def questions_block(qa: list[dict]) -> str:
    return "Questions:\n" + "\n".join(f"{i}. {x['q']}" for i, x in enumerate(qa, 1))


def files_block(incs: list[dict]) -> str:
    return "\n".join(f"=== FILE: {x['id'].lower()}.md ===\n{x['text']}" for x in incs)


def run_mode(mode: str, incs: list[dict], qa: list[dict], pacer: Pacer) -> dict:
    run = Run(f"lab3-subagent-{mode}")
    files = files_block(incs)
    sub_usage = None
    summary = None
    if mode == "direct":
        main_user = f"Here are {len(incs)} incident reports.\n\n{files}\n\n{questions_block(qa)}\n\n{ANSWER_FORMAT}"
    else:
        sub_system = SUB_GENERIC if mode == "generic" else SUB_FOCUSED
        sub_user = f"{files}\n\n{questions_block(qa)}" if mode == "focused" else files
        summary, sub_usage = ask(run, [{"role": "system", "content": sub_system},
                                       {"role": "user", "content": sub_user}], pacer, max_tokens=3000)
        (run.dir / "subagent_summary.md").write_text(summary, encoding="utf-8")
        main_user = (f"A subagent read {len(incs)} incident reports and returned this summary:\n\n{summary}\n\n"
                     f"{questions_block(qa)}\n\n{ANSWER_FORMAT}")
    answer, main_usage = ask(run, [{"role": "system", "content": MAIN_SYSTEM},
                                   {"role": "user", "content": main_user}], pacer, max_tokens=2000)
    marks = grade(answer, qa)
    res = {
        "mode": mode, "run": run.dir.name,
        "main_prompt_tokens": main_usage["prompt_tokens"],
        "sub_prompt_tokens": sub_usage["prompt_tokens"] if sub_usage else 0,
        "summary_chars": len(summary) if summary else None,
        "score": sum(marks), "marks": marks, "answer": answer,
    }
    save_json(run, "results.json", {"qa": qa, **res})
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modes", default="direct,generic,focused")
    ap.add_argument("--files", type=int, default=50)
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--tpm", type=int, default=200_000)
    args = ap.parse_args()
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    for m in modes:
        if m not in ("direct", "generic", "focused"):
            raise SystemExit(f"cách không có: {m}")

    incs = make_incidents(args.files, args.seed)
    qa = questions_and_answers(incs)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for old in DATA_DIR.glob("inc-*.md"):
        old.unlink()
    for x in incs:
        (DATA_DIR / f"{x['id'].lower()}.md").write_text(x["text"], encoding="utf-8")
    total_chars = sum(len(x["text"]) for x in incs)
    print(f"{len(incs)} file, {total_chars} ký tự (~{total_chars // 4} token ước tính), ghi ở {DATA_DIR}")
    print("Đáp án:")
    for i, x in enumerate(qa, 1):
        print(f"  {i}. [{x['kind']}] {' / '.join(x['expect'])}")

    pacer = Pacer(args.tpm)
    results = []
    for m in modes:
        print(f"\n--- {m} ---", flush=True)
        r = run_mode(m, incs, qa, pacer)
        results.append(r)
        print(f"  run: {r['run']}")
        print(f"  context cửa sổ chính: {r['main_prompt_tokens']} token; subagent đọc: {r['sub_prompt_tokens']} token")
        print("  chấm: " + " ".join(f"{i}{'✓' if ok else '✗'}" for i, ok in enumerate(r["marks"], 1))
              + f"  = {r['score']}/{len(qa)}")
        for ln in r["answer"].splitlines()[:8]:
            print(f"    {one_line(ln, 90)}")

    print(f"\n{'cách':<8} {'context chính':>14} {'subagent':>9} {'tổng input':>11} {'điểm':>5}")
    for r in results:
        print(f"{r['mode']:<8} {r['main_prompt_tokens']:>14} {r['sub_prompt_tokens']:>9} "
              f"{r['main_prompt_tokens'] + r['sub_prompt_tokens']:>11} {r['score']:>3}/{len(qa)}")


if __name__ == "__main__":
    main()
