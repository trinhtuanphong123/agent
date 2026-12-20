"""Chia số token input của một lượt thành 5 phần, theo bước 2 của bài audit:

  1. system     : system prompt
  2. tools      : định nghĩa tool (JSON gửi đi)
  3. history    : các lượt trước (tin nhắn user cũ, lời của model kèm tool_calls)
  4. retrieved  : nội dung truy xuất = mọi kết quả tool (role "tool")
  5. current    : tin nhắn user gần nhất (câu hỏi/nhiệm vụ hiện tại)

Cách đếm: ước lượng từng phần theo số ký tự, rồi hiệu chỉnh tỉ lệ sao cho tổng khớp đúng
prompt_tokens mà nhà cung cấp báo trong response. Tổng là số thật; cách chia giữa các phần là
ước lượng (tokenizer mỗi model khác nhau, và mỗi request còn vài token định dạng).

    python tools/count_sections.py                # lần chạy mới nhất, lượt ở giữa
    python tools/count_sections.py --turn 15
    python tools/count_sections.py --all          # 5 con số cho mọi lượt, để thấy cái gì phình ra
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm import message_text, normalize_usage, resolve_run  # noqa: E402

PARTS = ["system", "tools", "history", "retrieved", "current"]


def split_sections(req: dict) -> dict[str, int]:
    """Số ký tự của từng phần."""
    msgs = req.get("messages", [])
    size = dict.fromkeys(PARTS, 0)
    last_user = max((i for i, m in enumerate(msgs) if m.get("role") == "user"), default=-1)
    for i, m in enumerate(msgs):
        n = len(message_text(m))
        role = m.get("role")
        if role == "system":
            size["system"] += n
        elif role == "tool":
            size["retrieved"] += n
        elif i == last_user:
            size["current"] += n
        else:
            size["history"] += n
    size["tools"] = len(json.dumps(req.get("tools") or [], ensure_ascii=False)) if req.get("tools") else 0
    return size


def calibrate(chars: dict[str, int], actual: int) -> dict[str, int]:
    est = {k: v / 4 for k, v in chars.items()}
    total = sum(est.values()) or 1
    scale = actual / total if actual else 1
    return {k: round(v * scale) for k, v in est.items()}


def load(run: Path, turn: int) -> tuple[dict, int]:
    req = json.loads((run / f"turn_{turn:02d}.request.json").read_text(encoding="utf-8"))
    rf = run / f"turn_{turn:02d}.response.json"
    actual = 0
    if rf.exists():
        actual = normalize_usage(json.loads(rf.read_text(encoding="utf-8")).get("usage"))["prompt_tokens"]
    return req, actual


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", nargs="?")
    ap.add_argument("--turn", type=int)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()

    run = resolve_run(a.run)
    n_turns = len(list(run.glob("turn_*.request.json")))
    if not n_turns:
        raise SystemExit(f"{run} chưa có lượt nào")

    if a.all:
        print(f"== {run.name}   (token, đã hiệu chỉnh theo prompt_tokens thật)")
        print(f"{'lượt':>4} " + " ".join(f"{p:>10}" for p in PARTS) + f" {'TỔNG':>10}")
        for t in range(1, n_turns + 1):
            req, actual = load(run, t)
            tok = calibrate(split_sections(req), actual)
            print(f"{t:>4} " + " ".join(f"{tok[p]:>10,}" for p in PARTS) + f" {actual or sum(tok.values()):>10,}")
        return

    turn = a.turn or (n_turns + 1) // 2
    req, actual = load(run, turn)
    chars = split_sections(req)
    tok = calibrate(chars, actual)
    total = sum(tok.values()) or 1
    print(f"== {run.name}   lượt {turn}/{n_turns}")
    print(f"prompt_tokens thật: {actual:,}" if actual else "Không có usage thật, chỉ là ước lượng ký tự/4")
    print(f"{'phần':<10} {'ký tự':>10} {'token':>9} {'%':>6}")
    for p in PARTS:
        pct = 100 * tok[p] / total
        print(f"{p:<10} {chars[p]:>10,} {tok[p]:>9,} {pct:>5.1f}%  {'#' * round(pct / 2)}")


if __name__ == "__main__":
    main()
