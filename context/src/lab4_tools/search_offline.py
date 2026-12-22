"""Thí nghiệm 2a (Level 1, miễn phí, không gọi model): "search bằng câu user vừa hỏi".

App tự chọn tool trước khi agent đọc được dòng log nào: lấy câu user (hoặc cả đoạn chat) làm query,
chạy BM25 trên tên + mô tả của 997 tool được phép, đưa top-k cho model. Script in thứ hạng của
tool đáp án trong từng cách lấy query.

    python lab4_tools/search_offline.py                 # các tình huống S1-S4, top 10
    python lab4_tools/search_offline.py --k 20
    python lab4_tools/search_offline.py --query "gitlab deployments"   # thử query của riêng bạn
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import world  # noqa: E402
from scenarios import SCENARIOS  # noqa: E402


def rank(query: str, targets: list[str], k: int) -> tuple[str, list[str]]:
    hits = world.index().search(query, 1000)
    names = [n for n, _ in hits]
    best = min((names.index(x) + 1 for x in targets if x in names), default=None)
    if best is None:
        where = "không có" if not hits else "không khớp"
    else:
        where = f"#{best}" + ("" if best <= k else f" (ngoài top {k})")
    return where, names[:k]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--query", default=None)
    ap.add_argument("--show", type=int, default=5, help="in bao nhiêu kết quả đầu")
    a = ap.parse_args()

    if a.query:
        for i, (n, s) in enumerate(world.index().search(a.query, a.k), 1):
            print(f"{i:>3}. {s:5.2f}  {world.brief_line(n)[:110]}")
        return

    print(f"Catalog: {len(world.permitted())} tool được phép. Tool đáp án = gold + accept.\n")
    print(f"| Tình huống | Query lấy từ | Hạng tool đáp án | {a.show} kết quả đầu |")
    print("|---|---|---|---|")
    for s in SCENARIOS:
        if not s["gold"]:
            continue
        targets = s["gold"] + s["accept"]
        last_user = next(m["content"] for m in reversed(s["messages"]) if m["role"] == "user")
        whole = " ".join(m["content"] for m in s["messages"])
        for label, q in (("câu user cuối", last_user), ("cả đoạn chat", whole)):
            where, top = rank(q, targets, a.k)
            print(f"| {s['id']} | {label} | {where} | {', '.join(top[:a.show]) or '(rỗng)'} |")
    print("\nCâu user cuối của S3 là: " + repr(SCENARIOS[2]["messages"][-1]["content"]))
    print("Thử query do bạn tự viết (như model sẽ viết ở Level 2): --query \"...\"")


if __name__ == "__main__":
    main()
