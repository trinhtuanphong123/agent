"""Thí nghiệm 2: dấu thời gian phá cache.

Một system prompt lớn và cố định (một "sổ tay vận hành" giả, mặc định ~8K token), gửi theo
nhiều biến thể, mỗi biến thể lặp vài lần, rồi đọc số token đọc từ cache ở từng lượt.

Biến thể (chạy theo thứ tự bạn đưa, mặc định cả bốn):
  same      system giữ nguyên, câu hỏi giữ nguyên           -> từ lần 2 nên có cache
  ts_start  dấu thời gian ở ĐẦU system (đổi mỗi request)    -> dự đoán: không có cache
  ts_end    dấu thời gian ở CUỐI system                     -> phần sổ tay phía trước vẫn chung
  ts_user   system giữ nguyên, dấu thời gian trong tin user -> cách sửa đúng
  ts_tail   system + tin user đầu giữ nguyên, dấu thời gian ở một tin user THỨ HAI phía sau
            (giống dòng nhắc ở đuôi của Lab 2). Không chạy mặc định; thêm sau Lab 3 bước 2d.

    python lab3_experiments/cache_probe.py
    python lab3_experiments/cache_probe.py --variants same,ts_start --repeat 3
    python lab3_experiments/cache_probe.py --size 600            # prefix ngắn: dưới ngưỡng cache?
    python lab3_experiments/cache_probe.py --gap 10              # chờ lâu hơn giữa hai request

Gemini trả trường cached_tokens CHỈ ở lượt trúng cache; thiếu trường thì in '-' (= trượt).
Cache ngầm của Gemini không được bảo đảm, nên một lần không thấy cache chưa phải là kết luận.
Xem thêm: python tools/prefix_check.py <run>  để thấy byte khác nhau đầu tiên giữa các lượt.
"""
from __future__ import annotations

import argparse
import random
import time
from datetime import datetime

from common import Pacer, Run, ask, handbook, save_json

QUESTION = "According to the handbook, which rule number covers the first item of section 1? Reply in one line."
VARIANTS = ["same", "ts_start", "ts_end", "ts_user", "ts_tail"]
DEFAULT = ["same", "ts_start", "ts_end", "ts_user"]


def now() -> str:
    return datetime.now().isoformat(timespec="microseconds")


def build(variant: str, book: str) -> list[dict]:
    system = book
    user = QUESTION
    if variant == "ts_start":
        system = f"Current time: {now()}\n\n{book}"
    elif variant == "ts_end":
        system = f"{book}\n\nCurrent time: {now()}"
    elif variant == "ts_user":
        user = f"Current time: {now()}\n\n{QUESTION}"
    elif variant == "ts_tail":
        return [{"role": "system", "content": system}, {"role": "user", "content": user},
                {"role": "assistant", "content": "Noted."},
                {"role": "user", "content": f"Current time: {now()}. Please answer the question above."}]
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variants", default=",".join(DEFAULT))
    ap.add_argument("--repeat", type=int, default=2, help="số lần gửi mỗi biến thể")
    ap.add_argument("--size", type=int, default=8000, help="độ dài sổ tay ước tính (token)")
    ap.add_argument("--gap", type=float, default=3, help="số giây chờ giữa hai request")
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--tpm", type=int, default=200_000)
    args = ap.parse_args()

    variants = [v.strip() for v in args.variants.split(",") if v.strip()]
    for v in variants:
        if v not in VARIANTS:
            raise SystemExit(f"biến thể không có: {v} (có: {', '.join(VARIANTS)})")

    # Mỗi mục sổ tay ~ 6 dòng x ~200 ký tự ~ 300 token.
    rng = random.Random(args.seed)
    book = handbook(rng, max(args.size // 300, 1))
    run = Run(f"lab3-cache-{args.size}")
    pacer = Pacer(args.tpm)
    print(f"Sổ tay: {len(book)} ký tự (~{len(book) // 4} token ước tính). Ghi vào {run.dir}")
    print(f"{'lượt':>4}  {'biến thể':<9} {'lần':>3}  {'prompt':>7}  {'cached':>7}  {'hit%':>5}")

    results = []
    for v in variants:
        for rep in range(1, args.repeat + 1):
            if run.turn:
                time.sleep(args.gap)
            _, u = ask(run, build(v, book), pacer, max_tokens=300)
            hit = u["cached_tokens"] / u["prompt_tokens"] * 100 if u["prompt_tokens"] else 0
            cached = u["cached_tokens"] if u["cache_reported"] else "-"
            print(f"{run.turn:>4}  {v:<9} {rep:>3}  {u['prompt_tokens']:>7}  {cached!s:>7}  {hit:>4.0f}%", flush=True)
            results.append({"turn": run.turn, "variant": v, "rep": rep, "prompt_tokens": u["prompt_tokens"],
                            "cached_tokens": u["cached_tokens"], "cache_reported": u["cache_reported"]})

    save_json(run, "results.json", {"args": vars(args), "book_chars": len(book), "results": results})
    print(f"\nĐã ghi {run.dir / 'results.json'}")
    print(f"Xem byte khác nhau đầu tiên: python tools/prefix_check.py {run.dir.name}")


if __name__ == "__main__":
    main()
