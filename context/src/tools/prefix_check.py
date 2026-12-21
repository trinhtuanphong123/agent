"""Kiểm phần đầu (prefix) của request có giữ nguyên từng byte giữa các lượt liền nhau không.

Prompt cache chỉ dùng lại được phần đầu giống hệt lượt trước. Công cụ này đo thẳng điều đó,
không phụ thuộc nhà cung cấp có báo số token cache hay không (Gemini OpenAI-compatible không báo).

Với mỗi cặp lượt N -> N+1, nó dựng request thành một chuỗi theo thứ tự mà nhà cung cấp ghép
prompt, rồi tìm ký tự khác nhau đầu tiên:
  - Anthropic / mặc định: tools -> system -> messages
  - Gemini:               system -> tools -> messages

    python tools/prefix_check.py                    # lần chạy mới nhất, mọi cặp lượt
    python tools/prefix_check.py <run>
    python tools/prefix_check.py --detail 10        # in đoạn chữ quanh chỗ khác nhau giữa lượt 10 và 11
    python tools/prefix_check.py --order gemini     # ép thứ tự ghép (anthropic | gemini)

Cột:
  tools / system   "=" giữ nguyên, "ĐỔI" có thay đổi
  msgs giữ         bao nhiêu message đầu của lượt N còn nguyên ở lượt N+1, trên tổng số message của lượt N
  vị trí lệch      vị trí ký tự khác nhau đầu tiên trong chuỗi ghép
  lệch ở           phần chứa chỗ lệch: tools, system, hoặc messages[i] (đánh số như show_turn)
  dùng lại         vị trí lệch / độ dài request lượt N: phần của lượt trước có thể đọc từ cache
Chỉ thấy được chỗ lệch ĐẦU TIÊN: nếu system đã lệch thì thay đổi của tools phía sau bị che,
nên xem thêm cột tools / system.
Một agent đúng: tools "=", system "=", msgs giữ đủ (k/k), dùng lại ~100% ở mọi cặp.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm import resolve_run  # noqa: E402


def dumps(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def parts(req: dict) -> dict:
    msgs = req.get("messages", [])
    return {
        "tools": dumps(req.get("tools") or []),
        "system": "\n".join(m.get("content") or "" for m in msgs if m.get("role") == "system"
                            and isinstance(m.get("content"), str)),
        "messages": [dumps(m) for m in msgs if m.get("role") != "system"],
    }


def flatten(p: dict, order: list[str]) -> str:
    chunks = []
    for k in order:
        chunks.append("\n".join(p[k]) if k == "messages" else p[k])
    return "\n\u241e\n".join(chunks)


def first_diff(a: str, b: str) -> int:
    n = min(len(a), len(b))
    for i in range(n):
        if a[i] != b[i]:
            return i
    return n


def which_part(p: dict, order: list[str], pos: int) -> str:
    """Byte lệch nằm trong phần nào."""
    off = 0
    for k in order:
        if k == "messages":
            for i, m in enumerate(p["messages"]):
                if pos < off + len(m):
                    return f"messages[{i + 1}]"  # +1: đánh số như show_turn (system là [0])
                off += len(m) + 1
            return "cuối request"
        size = len(p[k]) + 3
        if pos < off + size:
            return k
        off += size
    return "cuối request"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", nargs="?")
    ap.add_argument("--order", choices=["anthropic", "gemini"])
    ap.add_argument("--detail", type=int, metavar="N", help="in đoạn chữ quanh chỗ lệch giữa lượt N và N+1")
    a = ap.parse_args()

    run = resolve_run(a.run)
    meta_f = run / "meta.json"
    meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
    is_gemini = meta.get("provider") == "gemini" or "gemini" in str(meta.get("model", ""))
    order_name = a.order or ("gemini" if is_gemini else "anthropic")
    order = ["system", "tools", "messages"] if order_name == "gemini" else ["tools", "system", "messages"]

    files = sorted(run.glob("turn_*.request.json"))
    if len(files) < 2:
        raise SystemExit(f"{run} cần ít nhất 2 lượt")
    reqs = [json.loads(f.read_text(encoding="utf-8")) for f in files]

    print(f"== {run.name}   thứ tự ghép: {' -> '.join(order)}")
    if a.detail:
        n = a.detail
        if not 1 <= n < len(reqs):
            raise SystemExit(f"--detail phải trong khoảng 1..{len(reqs) - 1}")
        pa, pb = parts(reqs[n - 1]), parts(reqs[n])
        sa, sb = flatten(pa, order), flatten(pb, order)
        pos = first_diff(sa, sb)
        print(f"Lượt {n} -> {n + 1}: lệch ở ký tự {pos:,}, thuộc {which_part(pb, order, pos)}")
        lo = max(pos - 120, 0)
        print(f"\n--- lượt {n}:\n...{sa[lo:pos]}[[{sa[pos:pos + 80]}]]...")
        print(f"\n--- lượt {n + 1}:\n...{sb[lo:pos]}[[{sb[pos:pos + 80]}]]...")
        print("\n([[ ]] đánh dấu chỗ bắt đầu khác nhau)")
        return

    print(f"{'cặp':>7} {'tools':>6} {'system':>7} {'msgs giữ':>9} {'vị trí lệch':>11} {'lệch ở':>14} {'dùng lại':>9}")
    reuse_all = []
    for n in range(1, len(reqs)):
        pa, pb = parts(reqs[n - 1]), parts(reqs[n])
        sa, sb = flatten(pa, order), flatten(pb, order)
        pos = first_diff(sa, sb)
        kept = 0
        for x, y in zip(pa["messages"], pb["messages"]):
            if x != y:
                break
            kept += 1
        reuse = 100 * pos / len(sa) if sa else 0
        reuse_all.append(reuse)
        print(f"{n:>3}->{n + 1:<3} {'=' if pa['tools'] == pb['tools'] else 'ĐỔI':>6} "
              f"{'=' if pa['system'] == pb['system'] else 'ĐỔI':>7} {f'{kept}/{len(pa['messages'])}':>9} "
              f"{pos:>11,} {which_part(pb, order, pos):>14} {reuse:>8.1f}%")
    print(f"\nTrung bình dùng lại được: {sum(reuse_all) / len(reuse_all):.1f}% của request lượt trước")
    print("Xem chỗ lệch cụ thể: python tools/prefix_check.py --detail <N>")


if __name__ == "__main__":
    main()
