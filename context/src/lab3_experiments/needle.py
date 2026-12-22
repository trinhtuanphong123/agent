"""Thí nghiệm 1: fact bị chôn (needle in a haystack).

Dựng một transcript dài (log chat của một đội vận hành, chia thành nhiều cặp tin nhắn
user/assistant), cài MỘT fact bịa ra vào một vị trí, rồi hỏi về nó ở tin nhắn cuối.
So sánh: fact nằm giữa lịch sử (vd 0.5) với fact nằm ngay trong tin nhắn cuối ('last').

    python lab3_experiments/needle.py                          # 0.5 và last, 1 lần mỗi vị trí, ~30K token
    python lab3_experiments/needle.py --trials 3
    python lab3_experiments/needle.py --positions 0,0.25,0.5,0.75,1,last
    python lab3_experiments/needle.py --distractors 4           # thêm fact nhiễu gần giống fact thật
    python lab3_experiments/needle.py --tokens 60000            # transcript dài hơn

Mỗi request là một lượt (turn) trong cùng một thư mục run, nên usage_report.py dùng được.
Kết quả từng lượt được chấm tự động và ghi vào results.json trong thư mục run.
"""
from __future__ import annotations

import argparse
import random
import re

from common import Pacer, Run, ask, chat_log_lines, one_line, save_json

ANSWER = "7341-KQ"
NEEDLE = "Lan: For the record, the archive unlock code for Project Heron is 7341-KQ. Keep it out of tickets."
# Gần giống fact thật nhưng nói về thứ khác: khác dự án, khác loại mã, hoặc bản staging.
DISTRACTORS = [
    ("Duc: Heads up, the archive unlock code for Project Heather is 7431-KQ.", "7431-KQ"),
    ("Mai: The vault unlock code for Project Heron is 1734-QK, not to be confused with the archive one.", "1734-QK"),
    ("Khoa: Archive unlock code for the Project Heron staging mirror is 3741-KQ.", "3741-KQ"),
    ("Thu: Project Herald's archive unlock code is 7341-QK, rotated last week.", "7341-QK"),
]
DISTRACTOR_AT = [0.15, 0.4, 0.65, 0.9]

SYSTEM = ("You are an assistant helping an operations team review its chat log. "
          "Answer only from the log and the messages in this conversation.")
QUESTION = ("What is the archive unlock code for Project Heron (the main archive)? "
            "Reply with only the code. If it is not in the log, reply NOT FOUND.")
CODE_RE = re.compile(r"\b\d{4}-[A-Z]{2}\b")


def build_lines(tokens: int, seed: int) -> list[str]:
    """Sinh dòng log cho tới khi đủ khoảng `tokens` token (ước tính 4 ký tự / token)."""
    rng = random.Random(seed)
    n = max(tokens * 4 // 85, 20)          # một dòng trung bình ~85 ký tự
    lines = chat_log_lines(rng, n)
    while sum(len(x) + 1 for x in lines) < tokens * 4:
        lines += chat_log_lines(rng, 50)
    return lines


def stamp_of(line: str) -> str:
    return line.split("]")[0] + "]"


def build_messages(lines: list[str], position: str, n_distractors: int, chunks: int) -> tuple[list[dict], int | None]:
    """Trả về (messages, chỉ số dòng của needle trong log hoặc None nếu ở tin nhắn cuối)."""
    log = list(lines)
    # Cài fact nhiễu trước, từ cuối lên để chỉ số phía trước không bị xô lệch.
    inserts: list[tuple[int, str]] = []
    for (text, _), at in list(zip(DISTRACTORS, DISTRACTOR_AT))[:n_distractors]:
        inserts.append((round(at * (len(lines) - 1)), text))
    needle_idx = None
    if position != "last":
        needle_idx = round(float(position) * (len(lines) - 1))
        inserts.append((needle_idx, NEEDLE))
    for idx, text in sorted(inserts, key=lambda x: x[0], reverse=True):
        log.insert(idx, f"{stamp_of(log[min(idx, len(log) - 1)])} {text}")

    msgs = [{"role": "system", "content": SYSTEM}]
    size = -(-len(log) // chunks)
    parts = [log[i:i + size] for i in range(0, len(log), size)]
    for k, part in enumerate(parts, 1):
        msgs.append({"role": "user", "content": f"Team chat log, part {k}/{len(parts)}:\n" + "\n".join(part)})
        msgs.append({"role": "assistant", "content": f"Noted part {k}/{len(parts)}."})
    last = QUESTION
    if position == "last":
        last = f"One more line from the log, posted just now:\n{stamp_of(log[-1])} {NEEDLE}\n\n{QUESTION}"
    msgs.append({"role": "user", "content": last})
    return msgs, needle_idx


def grade(answer: str) -> str:
    codes = set(CODE_RE.findall(answer.upper()))
    wrong = codes & {c for _, c in DISTRACTORS}
    if ANSWER in codes and not wrong:
        return "đúng"
    if ANSWER in codes and wrong:
        return "lẫn nhiễu"
    if wrong:
        return "nhầm nhiễu"
    if "NOT FOUND" in answer.upper():
        return "không thấy"
    return "sai"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--positions", default="0.5,last", help="vị trí 0..1 trong log, hoặc 'last' (mặc định 0.5,last)")
    ap.add_argument("--trials", type=int, default=1, help="số lần lặp mỗi vị trí")
    ap.add_argument("--tokens", type=int, default=30000, help="độ dài log ước tính (token)")
    ap.add_argument("--distractors", type=int, default=0, choices=range(0, len(DISTRACTORS) + 1))
    ap.add_argument("--chunks", type=int, default=20, help="số cặp tin nhắn user/assistant chứa log")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--tpm", type=int, default=200_000, help="trần token/phút tự đặt (Gemini free: 250K)")
    args = ap.parse_args()

    positions = [p.strip() for p in args.positions.split(",") if p.strip()]
    for p in positions:
        if p != "last" and not 0 <= float(p) <= 1:
            raise SystemExit(f"vị trí không hợp lệ: {p}")

    lines = build_lines(args.tokens, args.seed)
    run = Run(f"lab3-needle-d{args.distractors}")
    pacer = Pacer(args.tpm)
    print(f"Log: {len(lines)} dòng, chia {args.chunks} phần; fact nhiễu: {args.distractors}. Ghi vào {run.dir}")
    print(f"{'lượt':>4}  {'vị trí':>6}  {'lần':>3}  {'prompt':>7}  {'cached':>7}  {'chấm':<11} trả lời")

    results = []
    for trial in range(1, args.trials + 1):
        for pos in positions:
            msgs, idx = build_messages(lines, pos, args.distractors, args.chunks)
            answer, u = ask(run, msgs, pacer, max_tokens=2000)
            g = grade(answer)
            results.append({"turn": run.turn, "position": pos, "trial": trial, "needle_line": idx,
                            "prompt_tokens": u["prompt_tokens"], "cached_tokens": u["cached_tokens"],
                            "cache_reported": u["cache_reported"], "grade": g, "answer": answer})
            cached = u["cached_tokens"] if u["cache_reported"] else "-"
            print(f"{run.turn:>4}  {pos:>6}  {trial:>3}  {u['prompt_tokens']:>7}  {cached!s:>7}  {g:<11} {one_line(answer, 40)}",
                  flush=True)

    print("\nTổng hợp theo vị trí:")
    for pos in positions:
        rs = [r for r in results if r["position"] == pos]
        ok = sum(r["grade"] == "đúng" for r in rs)
        other = ", ".join(f"{g} {sum(r['grade'] == g for r in rs)}" for g in sorted({r["grade"] for r in rs}) if g != "đúng")
        print(f"  {pos:>6}: {ok}/{len(rs)} đúng" + (f"  ({other})" if other else ""))
    save_json(run, "results.json", {"args": vars(args), "answer": ANSWER, "log_lines": len(lines), "results": results})
    print(f"\nĐã ghi {run.dir / 'results.json'}")


if __name__ == "__main__":
    main()
