"""Bảng usage qua từng lượt: bao nhiêu token đọc từ cache, ghi cache, không cache, và chi phí.

    python tools/usage_report.py                      # lần chạy mới nhất
    python tools/usage_report.py <run>
    python tools/usage_report.py <runA> <runB>        # thêm bảng so sánh tổng (dùng cho Lab 2)

Cột:
  prompt   tổng token input của lượt (đã gồm cache)
  cached   token đọc từ cache (rẻ)            -> chỉ số quan trọng nhất của bước 7
  write    token ghi vào cache (đắt hơn input thường một chút, chỉ model có cache tường minh)
  uncached token input tính giá thường
  hit%     cached / prompt
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm import normalize_usage, resolve_run  # noqa: E402


def read_rows(run: Path) -> list[dict]:
    """Đọc usage từ chính các file response (nguồn gốc), không qua usage.jsonl."""
    files = sorted(run.glob("turn_*.response.json"))
    if not files:
        raise SystemExit(f"{run} chưa có lượt nào")
    rows = []
    for f in files:
        resp = json.loads(f.read_text(encoding="utf-8"))
        rows.append({"turn": int(f.name[5:7]), **normalize_usage(resp.get("usage"))})
    return rows


def totals(rows: list[dict]) -> dict:
    keys = ["prompt_tokens", "cached_tokens", "cache_write_tokens", "uncached_tokens", "completion_tokens"]
    t = {k: sum(r.get(k, 0) for r in rows) for k in keys}
    costs = [r["cost"] for r in rows if r.get("cost") is not None]
    t["cost"] = sum(costs) if costs else None
    t["turns"] = len(rows)
    return t


def fmt_cost(c) -> str:
    return f"${c:.4f}" if c is not None else "-"


def print_run(run: Path) -> dict:
    rows = read_rows(run)
    meta_f = run / "meta.json"
    meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
    print(f"\n== {run.name}   {meta.get('provider', '?')} / {meta.get('model', '?')}")
    print(f"{'lượt':>4} {'prompt':>9} {'cached':>9} {'write':>8} {'uncached':>9} {'output':>7} {'hit%':>6} {'cost':>9}")
    for r in rows:
        if r.get("cache_reported", True):
            hit = 100 * r["cached_tokens"] / r["prompt_tokens"] if r["prompt_tokens"] else 0
            c, w, u, h = f"{r['cached_tokens']:>9,}", f"{r['cache_write_tokens']:>8,}", f"{r['uncached_tokens']:>9,}", f"{hit:>5.1f}%"
        else:
            c, w, u, h = f"{'n/a':>9}", f"{'n/a':>8}", f"{'n/a':>9}", f"{'n/a':>6}"
        print(f"{r['turn']:>4} {r['prompt_tokens']:>9,} {c} {w} {u} {r['completion_tokens']:>7,} {h} "
              f"{fmt_cost(r.get('cost')):>9}")
    t = totals(rows)
    n_rep = sum(1 for r in rows if r.get("cache_reported", True))
    # all = mọi lượt có trường cache; partial = chỉ một số lượt có; none = không lượt nào có
    t["cache_reported"] = "all" if n_rep == len(rows) else ("partial" if n_rep else "none")
    hit = 100 * t["cached_tokens"] / t["prompt_tokens"] if t["prompt_tokens"] else 0
    if t["cache_reported"] == "none":
        c, w, u, h = f"{'n/a':>9}", f"{'n/a':>8}", f"{'n/a':>9}", f"{'n/a':>6}"
    else:
        mark = "*" if t["cache_reported"] == "partial" else ""
        c, w, u, h = (f"{t['cached_tokens']:>,}{mark}".rjust(9), f"{t['cache_write_tokens']:>8,}",
                      f"{t['uncached_tokens']:>,}{mark}".rjust(9), f"{hit:.1f}%{mark}".rjust(6))
    print(f"{'TỔNG':>4} {t['prompt_tokens']:>9,} {c} {w} {u} {t['completion_tokens']:>7,} {h} {fmt_cost(t['cost']):>9}")
    if t["cache_reported"] == "none":
        print("  n/a = response không có trường prompt_tokens_details.cached_tokens: nhà cung cấp không báo cache,"
              " nên KHÔNG kết luận được trúng hay trượt cache từ run này.")
    elif t["cache_reported"] == "partial":
        print(f"  * chỉ {n_rep}/{len(rows)} lượt có trường cached_tokens; lượt thiếu được tính là 0 token cache."
              " Hợp lý khi nhà cung cấp chỉ báo lúc trúng cache (Gemini endpoint OpenAI-compatible).")
    return t


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="*")
    a = ap.parse_args()
    runs = [resolve_run(r) for r in a.runs] or [resolve_run(None)]
    results = [(r.name, print_run(r)) for r in runs]
    if len(results) > 1:
        print("\n== So sánh tổng")
        print(f"{'run':<40} {'lượt':>4} {'prompt':>10} {'cached':>10} {'hit%':>6} {'cost':>9}")
        for name, t in results:
            hit = 100 * t["cached_tokens"] / t["prompt_tokens"] if t["prompt_tokens"] else 0
            mark = "*" if t["cache_reported"] == "partial" else ""
            c, h = ((f"{t['cached_tokens']:,}{mark}".rjust(10), f"{hit:.1f}%{mark}".rjust(6))
                    if t["cache_reported"] != "none" else (f"{'n/a':>10}", f"{'n/a':>6}"))
            print(f"{name[:40]:<40} {t['turns']:>4} {t['prompt_tokens']:>10,} {c} {h} {fmt_cost(t['cost']):>9}")


if __name__ == "__main__":
    main()
