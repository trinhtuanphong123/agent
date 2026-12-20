"""Agent nghiên cứu sản phẩm — bản Lab 1.

Nhiệm vụ: so sánh 3 vector database (tài liệu giả trong fake_web.py) theo 3 tiêu chí rồi ghi báo cáo.
Mỗi lượt gọi model được ghi lại trong runs/; dùng các dụng cụ trong tools/ để audit.

    python lab1_bad_agent/agent.py              # chạy với nhà cung cấp trong .env
    python lab1_bad_agent/agent.py --mock       # chạy thử miễn phí bằng model giả

Đừng sửa file này. Lab 2 là viết bản mới trong lab2_good_agent/.
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import fake_web  # noqa: E402
from llm import LLMError, Run, clean_message, normalize_usage  # noqa: E402

MAX_TURNS = 25

TASK = """Mình cần so sánh ba vector database: Kestrel DB, Marlin Vector và Osprey Index.
Với mỗi sản phẩm, hãy tìm:
  1. Giá gói Pro mỗi tháng (USD), đúng ở thời điểm hiện tại.
  2. Số vector tối đa ở gói Free.
  3. Có hybrid search chưa, và ở mức nào (GA, beta hay chưa có).
Đọc trang pricing, trang docs/limits và trang changelog của từng sản phẩm. Changelog mới hơn
trang pricing, nên nếu hai chỗ mâu thuẫn thì tin changelog.
Khi xong, ghi báo cáo bằng write_note, rồi trả lời mình bằng một bảng 3 dòng và một câu khuyến nghị
nên chọn sản phẩm nào cho một startup cần hybrid search ổn định với ngân sách dưới $50/tháng."""

TOOLS = [
    {"type": "function", "function": {
        "name": "search",
        "description": "Tìm các trang tài liệu liên quan. Trả về danh sách URL kèm tiêu đề.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string", "description": "Từ khoá, ví dụ tên sản phẩm"}},
            "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "fetch",
        "description": "Tải một trang tài liệu theo URL và trả về nội dung của trang.",
        "parameters": {"type": "object", "properties": {
            "url": {"type": "string", "description": "URL đầy đủ, lấy từ kết quả search"}},
            "required": ["url"]}}},
    {"type": "function", "function": {
        "name": "write_note",
        "description": "Ghi báo cáo cuối cùng ra file notes.md.",
        "parameters": {"type": "object", "properties": {
            "text": {"type": "string", "description": "Nội dung báo cáo (markdown)"}},
            "required": ["text"]}}},
]


def build_system_prompt() -> str:
    user = os.environ.get("LAB_USER_NAME", "Minh")
    now = datetime.now().isoformat(timespec="seconds")
    return f"""Bạn là trợ lý nghiên cứu sản phẩm cá nhân của {user}.
Thời điểm hiện tại: {now}
Người dùng: {user}

Cách làm việc:
- Dùng search để tìm URL, fetch để đọc từng trang, write_note để lưu báo cáo cuối cùng.
- Mỗi lượt chỉ gọi một tool, đọc kỹ kết quả rồi mới quyết định bước tiếp theo.
- Chỉ dựa vào nội dung đã fetch; không đoán con số. Nếu không tìm thấy, nói rõ là không tìm thấy.
- Ghi rõ nguồn (URL) cho từng con số trong báo cáo.
- Trả lời bằng tiếng Việt, ngắn gọn, ưu tiên bảng.
- Không bịa URL; chỉ fetch URL có trong kết quả search."""


def run_tool(name: str, args: dict, notes_file: Path) -> str:
    if name == "search":
        hits = fake_web.search(args.get("query", ""))
        return "\n".join(f"{url}  |  {title}" for url, title in hits) or "Không có kết quả."
    if name == "fetch":
        page = fake_web.get(args.get("url", ""))
        return page if page is not None else f"404 Not Found: {args.get('url')}"
    if name == "write_note":
        text = args.get("text", "")
        with open(notes_file, "a", encoding="utf-8") as f:
            f.write(text + "\n")
        return f"Đã ghi {len(text)} ký tự vào notes.md"
    return f"Lỗi: không có tool tên {name}"


def tools_for_turn(turn: int) -> list[dict]:
    # Tối ưu: sau 10 lượt thì chắc đã search xong, bỏ tool search cho request gọn hơn.
    if turn > 10:
        return [t for t in TOOLS if t["function"]["name"] != "search"]
    return TOOLS


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true", help="dùng model giả, không gọi API")
    a = ap.parse_args()
    if a.mock:
        os.environ["LLM_PROVIDER"] = "mock"

    try:
        run = Run("lab1-bad")
    except LLMError as e:
        raise SystemExit(f"LỖI: {e}")
    notes_file = run.dir / "notes.md"
    print(f"Run: {run.dir}\nModel: {run.cfg['provider']} / {run.cfg['model']}\n")

    messages: list[dict] = [{"role": "user", "content": TASK}]
    extra = {"parallel_tool_calls": False} if run.cfg["provider"] == "openrouter" else {}

    for turn in range(1, MAX_TURNS + 1):
        request_messages = [{"role": "system", "content": build_system_prompt()}] + messages
        try:
            resp = run.chat(request_messages, tools=tools_for_turn(turn), **extra)
        except LLMError as e:
            print(f"\nLỖI ở lượt {turn}: {e}")
            break
        msg = resp["choices"][0]["message"]
        messages.append(clean_message(msg))
        u = normalize_usage(resp.get("usage"))
        calls = msg.get("tool_calls") or []
        label = ", ".join(c["function"]["name"] for c in calls) or "(trả lời)"
        cost = f"${u['cost']:.4f}" if u["cost"] is not None else "-"
        print(f"lượt {turn:>2}: prompt {u['prompt_tokens']:>7,}  cached {u['cached_tokens']:>7,}  "
              f"{cost:>8}  -> {label}")

        if not calls:
            print("\n=== Trả lời cuối ===\n" + (msg.get("content") or "(trống)"))
            break
        for c in calls:
            try:
                args = json.loads(c["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            result = run_tool(c["function"]["name"], args, notes_file)
            messages.append({"role": "tool", "tool_call_id": c["id"], "content": result})
    else:
        print(f"\nDừng vì chạm giới hạn {MAX_TURNS} lượt.")

    print(f"\nTổng chi phí: ${run.cost:.4f}" if run.cost else "")
    print(f"Đã ghi {run.turn} lượt vào {run.dir}")
    print("Bắt đầu audit:  python tools/usage_report.py   |   python tools/count_sections.py --all")


if __name__ == "__main__":
    main()
