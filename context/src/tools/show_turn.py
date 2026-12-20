"""Xem đúng payload đã gửi ở một lượt: system prompt, danh sách tool, từng message và kích thước.

    python tools/show_turn.py                 # lần chạy mới nhất, lượt ở giữa
    python tools/show_turn.py --turn 12       # lượt 12
    python tools/show_turn.py <run> --turn 1 --full   # in toàn văn mọi message

<run> là đường dẫn thư mục trong runs/ hoặc một phần tên của nó.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm import message_text, resolve_run  # noqa: E402


def turn_files(run: Path) -> list[Path]:
    return sorted(run.glob("turn_*.request.json"))


def load_turn(run: Path, turn: int | None) -> tuple[int, dict, dict]:
    files = turn_files(run)
    if not files:
        raise SystemExit(f"{run} chưa có lượt nào")
    if turn is None:
        turn = (len(files) + 1) // 2
    req_f = run / f"turn_{turn:02d}.request.json"
    if not req_f.exists():
        raise SystemExit(f"Không có lượt {turn}. Run này có {len(files)} lượt.")
    resp_f = run / f"turn_{turn:02d}.response.json"
    req = json.loads(req_f.read_text(encoding="utf-8"))
    resp = json.loads(resp_f.read_text(encoding="utf-8")) if resp_f.exists() else {}
    return turn, req, resp


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", nargs="?")
    ap.add_argument("--turn", type=int)
    ap.add_argument("--full", action="store_true", help="in toàn văn mọi message")
    a = ap.parse_args()

    run = resolve_run(a.run)
    turn, req, resp = load_turn(run, a.turn)
    msgs = req.get("messages", [])
    print(f"== {run.name}   lượt {turn}/{len(turn_files(run))}   model {req.get('model')}")
    extra = {k: v for k, v in req.items() if k not in ("model", "messages", "tools")}
    if extra:
        print(f"-- Tham số khác: {json.dumps(extra, ensure_ascii=False)}")

    for m in msgs:
        if m.get("role") == "system":
            t = message_text(m)
            print(f"\n-- SYSTEM ({len(t):,} ký tự)\n{t}")

    tools = req.get("tools") or []
    names = [t.get("function", {}).get("name", t.get("type")) for t in tools]
    print(f"\n-- TOOLS ({len(tools)}): {', '.join(names) or '(không có)'}")

    print(f"\n-- MESSAGES ({len(msgs)}):")
    for i, m in enumerate(msgs):
        role = m.get("role")
        if role == "system":
            continue
        t = message_text(m)
        if a.full:
            print(f"\n[{i}] {role}  ({len(t):,} ký tự)\n{t}")
            continue
        if m.get("tool_calls"):
            calls = ", ".join(
                f"{tc['function']['name']}({tc['function']['arguments'][:60]})" for tc in m["tool_calls"])
            preview = (m.get("content") or "")[:40].replace("\n", " ") + f"  -> {calls}"
        else:
            preview = message_text(m)[:90].replace("\n", " ")
        print(f"  [{i:>2}] {role:<9} {len(t):>8,} ký tự  {preview}")

    u = resp.get("usage")
    if u:
        print(f"\n-- USAGE của lượt này: {json.dumps(u, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
