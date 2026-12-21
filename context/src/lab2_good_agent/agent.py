"""Agent nghiên cứu sản phẩm — bản Lab 2.

Nhiệm vụ: so sánh 3 vector database (tài liệu giả trong fake_web.py) theo 3 tiêu chí rồi ghi báo cáo.
Mỗi lượt gọi model được ghi lại trong runs/; dùng các dụng cụ trong tools/ để audit.

    python lab2_good_agent/agent.py              # chạy với nhà cung cấp trong .env
    python lab2_good_agent/agent.py --mock       # chạy thử miễn phí bằng model giả

Bước 1 (system ổn định): bỏ thời điểm hiện tại khỏi system prompt, thay bằng tool get_current_time.
Kết quả tool được nối vào cuối messages nên không đổi phần đầu request. Tên người dùng giữ trong
system vì nó không đổi giữa các lượt.

Bước 2 (tools cố định): bỏ tools_for_turn(), gửi cùng một danh sách TOOLS ở mọi lượt.
Chuyển việc chặn search vào run_tool(): không chặn cứng theo số lượt (tránh chặn sớm khi chưa tìm đủ
sản phẩm), mà theo dõi tập URL đã thấy và chặn khi có 2 lần search liên tiếp không trả về URL mới nào
(tức tập URL đã biết lặp lại tới lần thứ 3).

Bước 3 (nhắc mục tiêu ở đuôi): cứ REMINDER_EVERY lượt, nối một tin nhắn user chứa bản tóm gọn mục tiêu
vào sau các kết quả tool. Chỉ nối thêm, không sửa hay xoá bản nhắc cũ, nên prefix vẫn giữ nguyên.
Bản nhắc chỉ nhắc lại những gì TASK và system prompt đã nói, không thêm luật mới và không kèm checklist
trang đã đọc / còn thiếu: bước này chỉ đổi VỊ TRÍ của mục tiêu (kiểm H1), không đổi nội dung.

Bước 4 (kết quả tool ra disk): fetch ghi cả trang ra runs/<run>/pages/ và chỉ trả về biên nhận
(đường dẫn tương đối + số dòng, số ký tự). Đọc trang bằng grep / read_file, cả hai có giới hạn đầu ra
(mỗi kết quả tool dưới ~8.000 ký tự) và báo rõ khi bị cắt. Chỉ đọc được file trong pages/.

Bước 4b (sửa nguyên nhân run lab2-s4 #1 chạm MAX_TURNS): khi grep bị cắt, báo thêm số dòng khớp theo
từng nhánh của pattern (vd 'Pro': 41, 'Free': 2) để model biết nhánh nào cần bỏ hay làm hẹp.
Không tăng MAX_TURNS: đó chỉ che triệu chứng.

Bản cuối (lab2-final), sau khi 3/3 run lab2-s4b chạm trần 25 lượt:
- Hạ số lượt tối thiểu: bỏ luật "mỗi lượt chỉ gọi một tool" có từ Lab 1, cho model gọi nhiều tool độc lập
  trong một lượt (fetch nhiều URL, grep nhiều file). Tối thiểu từ ~22 lượt xuống ~6-8 lượt.
- Đặt lại ngân sách lượt: MAX_TURNS = 40 (tối thiểu cũ 22 + dự phòng), làm lưới an toàn vì cách đi của
  model vẫn dao động. Đây là đặt lại cho đúng với thiết kế mới, không phải che triệu chứng.
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "lab1_bad_agent"))

import fake_web  # noqa: E402
from llm import LLMError, Run, clean_message, normalize_usage  # noqa: E402

MAX_TURNS = 40

# Giới hạn đầu ra của grep / read_file: mỗi kết quả tool phải dưới ~8.000 ký tự (tiêu chí 2).
GREP_MAX_LINES = 20      # 20 dòng x 300 ký tự = 6.000 ký tự, còn chỗ cho số dòng và lời báo
LINE_MAX_CHARS = 300     # trang giả có dòng dài hơn 400 ký tự, nên phải cắt cả từng dòng
READ_MAX_LINES = 30
READ_MAX_CHARS = 6000
REMINDER_EVERY = 4  # nhắc sau lượt 4, 8, 12, ... (run thường dài 13-18 lượt -> 3-4 bản nhắc)

# Bản nhắc cố định (tất định): cùng một chuỗi mỗi lần, không phụ thuộc trạng thái run.
REMINDER = """[Nhắc lại mục tiêu]
Yêu cầu: so sánh Kestrel DB, Marlin Vector và Osprey Index. Với mỗi sản phẩm cần:
  1. Giá gói Pro mỗi tháng (USD), đúng ở thời điểm hiện tại.
  2. Số vector tối đa ở gói Free.
  3. Hybrid search: GA, beta hay chưa có.
Nguồn phải đọc: trang pricing, docs/limits và changelog của từng sản phẩm. Changelog mâu thuẫn với pricing thì tin changelog.
Kết quả cần có: ghi báo cáo bằng write_note, rồi trả lời bằng bảng 3 dòng và một câu khuyến nghị cho startup cần hybrid search ổn định, ngân sách dưới $50/tháng.
Không được: đoán con số; ghi số không có trong nội dung đã fetch; bịa URL hoặc nguồn."""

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
        "description": ("Tải một trang tài liệu theo URL và LƯU RA FILE; không trả về nội dung trang. "
                        "Trả về đường dẫn file và kích thước. Đọc file bằng grep hoặc read_file."),
        "parameters": {"type": "object", "properties": {
            "url": {"type": "string", "description": "URL đầy đủ, lấy từ kết quả search"}},
            "required": ["url"]}}},
    {"type": "function", "function": {
        "name": "grep",
        "description": ("Tìm các dòng khớp pattern (regex, không phân biệt hoa thường) trong một file đã fetch. "
                        f"Trả về tối đa {GREP_MAX_LINES} dòng, mỗi dòng kèm số dòng và cắt ở {LINE_MAX_CHARS} ký tự."),
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string", "description": "Đường dẫn file do fetch trả về, ví dụ pages/marlin_docs_limits.md"},
            "pattern": {"type": "string", "description": "Từ khoá hoặc regex, ví dụ 'free tier' hoặc 'price|\\$'"}},
            "required": ["path", "pattern"]}}},
    {"type": "function", "function": {
        "name": "read_file",
        "description": ("Đọc một khoảng dòng của file đã fetch, bắt đầu từ dòng start (đếm từ 1). "
                        f"Tối đa {READ_MAX_LINES} dòng và {READ_MAX_CHARS} ký tự mỗi lần."),
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string", "description": "Đường dẫn file do fetch trả về"},
            "start": {"type": "integer", "description": "Dòng bắt đầu, đếm từ 1"},
            "n": {"type": "integer", "description": f"Số dòng muốn đọc, tối đa {READ_MAX_LINES}"}},
            "required": ["path", "start", "n"]}}},
    {"type": "function", "function": {
        "name": "write_note",
        "description": "Ghi báo cáo cuối cùng ra file notes.md.",
        "parameters": {"type": "object", "properties": {
            "text": {"type": "string", "description": "Nội dung báo cáo (markdown)"}},
            "required": ["text"]}}},
    {"type": "function", "function": {
        "name": "get_current_time",
        "description": ("Trả về ngày giờ hiện tại (ISO 8601, có múi giờ). Gọi khi cần biết hôm nay là "
                        "ngày nào, ví dụ để so với ngày có hiệu lực ghi trong changelog."),
        "parameters": {"type": "object", "properties": {}}}},
]


def build_system_prompt() -> str:
    user = os.environ.get("LAB_USER_NAME", "Minh")
    return f"""Bạn là trợ lý nghiên cứu sản phẩm cá nhân của {user}.
Người dùng: {user}

Cách làm việc:
- Dùng search để tìm URL, fetch để lưu từng trang ra file, grep / read_file để đọc file đó,
  write_note để lưu báo cáo cuối cùng, get_current_time để biết ngày hiện tại.
- Được gọi nhiều tool trong một lượt khi các việc độc lập với nhau (ví dụ fetch nhiều URL, grep nhiều file);
  đọc kỹ kết quả rồi mới quyết định bước tiếp theo.
- Chỉ dựa vào nội dung đã fetch; không đoán con số. Nếu không tìm thấy, nói rõ là không tìm thấy.
- Ghi rõ nguồn (URL) cho từng con số trong báo cáo.
- Trả lời bằng tiếng Việt, ngắn gọn, ưu tiên bảng.
- Không bịa URL; chỉ fetch URL có trong kết quả search."""


def page_file_name(url: str) -> str:
    """https://marlin.example/docs/limits -> marlin_docs_limits.md (tất định, không có ngày giờ)."""
    rest = re.sub(r"^https?://", "", url).replace(".example", "")
    return re.sub(r"[^a-z0-9]+", "_", rest.lower()).strip("_") + ".md"


def safe_page_path(pages_dir: Path, path: str) -> Path | None:
    """Chỉ cho đọc file nằm trong pages/. Nhận cả 'pages/x.md' lẫn 'x.md'; chặn '../', đường dẫn tuyệt đối."""
    rel = path.strip().replace("\\", "/")
    if rel.startswith("pages/"):
        rel = rel[len("pages/"):]
    root = pages_dir.resolve()
    target = (root / rel).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        return None
    return target


def cut(line: str, limit: int = LINE_MAX_CHARS) -> str:
    return line if len(line) <= limit else line[:limit] + f" …[cắt, dòng dài {len(line)} ký tự]"


def tool_fetch(url: str, pages_dir: Path) -> str:
    page = fake_web.get(url)
    if page is None:
        return f"404 Not Found: {url}"
    name = page_file_name(url)
    (pages_dir / name).write_text(page, encoding="utf-8")
    lines = page.splitlines()
    title = lines[0].lstrip("# ").strip() if lines else ""
    return (f"Đã lưu pages/{name} ({len(lines)} dòng, {len(page):,} ký tự) - {title}. "
            "Nội dung KHÔNG nằm trong tin nhắn này: dùng grep(path, pattern) để tìm dòng chứa thông tin cần, "
            "rồi read_file(path, start, n) để đọc quanh dòng đó.")


def split_alternatives(pattern: str) -> list[str]:
    """Tách pattern theo dấu | ở tầng ngoài cùng: 'Pro|(a|b)|\\$' -> ['Pro', '(a|b)', '\\$']."""
    parts, cur, depth, i = [], "", 0, 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\" and i + 1 < len(pattern):
            cur += pattern[i:i + 2]
            i += 2
            continue
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch == "|" and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
        i += 1
    parts.append(cur)
    return [x for x in parts if x]


def count_lines(alt: str, lines: list[str]) -> int:
    try:
        rx = re.compile(alt, re.IGNORECASE)
    except re.error:
        rx = re.compile(re.escape(alt), re.IGNORECASE)
    return sum(1 for line in lines if rx.search(line))


def tool_grep(path: str, pattern: str, pages_dir: Path) -> str:
    f = safe_page_path(pages_dir, path)
    if f is None:
        return f"Lỗi: không có file {path!r} trong pages/. Chỉ đọc được file do fetch trả về."
    try:
        rx = re.compile(pattern, re.IGNORECASE)
    except re.error:
        rx = re.compile(re.escape(pattern), re.IGNORECASE)  # regex hỏng thì tìm như chuỗi thường
    lines = f.read_text(encoding="utf-8").splitlines()
    hits = [(i, line) for i, line in enumerate(lines, 1) if rx.search(line)]
    if not hits and re.escape(pattern) != pattern:
        # vd model gõ "$59": regex hợp lệ nhưng "$" là cuối dòng nên không khớp gì -> thử như chuỗi thường
        lit = re.compile(re.escape(pattern), re.IGNORECASE)
        hits = [(i, line) for i, line in enumerate(lines, 1) if lit.search(line)]
    if not hits:
        return f"Không có dòng nào khớp {pattern!r} trong {path}."
    out = [f"{i}: {cut(line)}" for i, line in hits[:GREP_MAX_LINES]]
    if len(hits) > GREP_MAX_LINES:
        out.append(f"…còn {len(hits) - GREP_MAX_LINES} dòng khớp nữa không hiện (tổng {len(hits)} dòng khớp).")
        # Bước 4b: chỉ cho model nhánh nào làm kết quả phình ra, để nó biết bỏ hay làm hẹp nhánh nào.
        alts = split_alternatives(pattern)
        if len(alts) > 1:
            counts = ", ".join(f"'{a}': {count_lines(a, lines)}" for a in alts)
            out.append(f"Số dòng khớp theo từng nhánh của pattern: {counts}.")
        out.append("Thu hẹp pattern: bỏ hoặc làm hẹp nhánh khớp nhiều dòng (vd \\bPro\\b để chỉ khớp nguyên từ).")
    return "\n".join(out)


def tool_read_file(path: str, start, n, pages_dir: Path) -> str:
    f = safe_page_path(pages_dir, path)
    if f is None:
        return f"Lỗi: không có file {path!r} trong pages/. Chỉ đọc được file do fetch trả về."
    lines = f.read_text(encoding="utf-8").splitlines()
    try:
        start, n = max(1, int(start)), max(1, int(n))
    except (TypeError, ValueError):
        return "Lỗi: start và n phải là số nguyên."
    if start > len(lines):
        return f"Lỗi: file chỉ có {len(lines)} dòng."
    n = min(n, READ_MAX_LINES)
    out, used = [], 0
    for i in range(start, min(start + n, len(lines) + 1)):
        row = f"{i}: {lines[i - 1]}"
        if used + len(row) > READ_MAX_CHARS:
            out.append(f"…dừng ở dòng {i - 1} vì chạm giới hạn {READ_MAX_CHARS} ký tự. Đọc tiếp từ dòng {i}.")
            break
        out.append(row)
        used += len(row)
    else:
        last = min(start + n - 1, len(lines))
        if last < len(lines):
            out.append(f"(hết đoạn: dòng {start}-{last} trên tổng {len(lines)} dòng)")
    return "\n".join(out)


def run_tool(name: str, args: dict, notes_file: Path, search_state: dict) -> str:
    pages_dir = notes_file.parent / "pages"
    if name == "search":
        hits = fake_web.search(args.get("query", ""))
        if not hits:
            return "Không có kết quả."
        urls = {url for url, _ in hits}
        seen_urls: set[str] = search_state.setdefault("seen_urls", set())
        new_urls = urls - seen_urls
        if new_urls:
            seen_urls.update(new_urls)
            search_state["no_new_count"] = 0
        else:
            search_state["no_new_count"] = search_state.get("no_new_count", 0) + 1
            if search_state["no_new_count"] >= 2:
                return (
                    "Đã có 2 lần search liên tiếp không trả về URL mới nào (mọi URL tìm được "
                    "đều đã có ở lịch sử phía trên). Hãy xem các URL đã nhận là kết quả cuối; "
                    "dừng gọi search lặp lại (chỉ làm đầy context) — hãy dùng fetch để đọc các "
                    "URL còn thiếu, đổi từ khóa sang sản phẩm chưa có URL, hoặc write_note nếu "
                    "đã đủ dữ liệu."
                )
        return "\n".join(f"{url}  |  {title}" for url, title in hits)
    if name == "fetch":
        return tool_fetch(args.get("url", ""), pages_dir)
    if name == "grep":
        return tool_grep(args.get("path", ""), args.get("pattern", ""), pages_dir)
    if name == "read_file":
        return tool_read_file(args.get("path", ""), args.get("start", 1), args.get("n", READ_MAX_LINES), pages_dir)
    if name == "write_note":
        text = args.get("text", "")
        with open(notes_file, "a", encoding="utf-8") as f:
            f.write(text + "\n")
        return f"Đã ghi {len(text)} ký tự vào notes.md"
    if name == "get_current_time":
        return datetime.now().astimezone().isoformat(timespec="seconds")
    return f"Lỗi: không có tool tên {name}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true", help="dùng model giả, không gọi API")
    a = ap.parse_args()
    if a.mock:
        os.environ["LLM_PROVIDER"] = "mock"

    try:
        run = Run("lab2-final")
    except LLMError as e:
        raise SystemExit(f"LỖI: {e}")
    notes_file = run.dir / "notes.md"
    (run.dir / "pages").mkdir(exist_ok=True)
    print(f"Run: {run.dir}\nModel: {run.cfg['provider']} / {run.cfg['model']}\n")

    messages: list[dict] = [{"role": "user", "content": TASK}]
    search_state: dict = {"seen_urls": set(), "no_new_count": 0}
    extra = {}  # bản cuối: cho phép gọi nhiều tool một lượt trên mọi nhà cung cấp

    for turn in range(1, MAX_TURNS + 1):
        request_messages = [{"role": "system", "content": build_system_prompt()}] + messages
        try:
            resp = run.chat(request_messages, tools=TOOLS, **extra)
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
            result = run_tool(c["function"]["name"], args, notes_file, search_state)
            messages.append({"role": "tool", "tool_call_id": c["id"], "content": result})
        if turn % REMINDER_EVERY == 0:
            # Đặt SAU mọi tin tool của lượt này: assistant(tool_calls) -> tool... -> user(nhắc).
            messages.append({"role": "user", "content": REMINDER})
            print("         + nối bản nhắc mục tiêu")
    else:
        print(f"\nDừng vì chạm giới hạn {MAX_TURNS} lượt.")

    print(f"\nTổng chi phí: ${run.cost:.4f}" if run.cost else "")
    print(f"Đã ghi {run.turn} lượt vào {run.dir}")
    print("Bắt đầu audit:  python tools/usage_report.py   |   python tools/count_sections.py --all")


if __name__ == "__main__":
    main()
