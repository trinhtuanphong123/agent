# Audit lại agent Lab 2 (bản cuối)

Làm lại 7 bước audit của Lab 1 trên một run của bản cuối, để so trực tiếp với `lab1_bad_agent/AUDIT.md`.

- Run: `runs/20261222-005517-lab2-final` (run giữa trong 3 run bản cuối)
- Model: `gemini-3.5-flash-lite` (Gemini OpenAI-compatible endpoint, Free Tier)
- Số lượt: 6   Thời gian: 9 giây   Lỗi 429: không   Kết quả: đúng 9/9

## 1. Ghi lại payload một lượt giữa cuộc hội thoại

Lệnh: `python tools/show_turn.py 20261222-005517-lab2-final --turn 4`

Lượt 4 (`prompt_tokens: 13,923`) gồm:
- `SYSTEM`: 673 ký tự. Không còn timestamp. Có thêm dòng cho phép gọi nhiều tool trong một lượt.
- `TOOLS`: 6 tool `search, fetch, grep, read_file, write_note, get_current_time`.
- `MESSAGES`: 26 phần tử. Các tin `assistant` gọi nhiều tool cùng lúc: 3 lần `search` ở lượt 1, 9 lần `fetch` ở lượt 2, 9 lần `grep` ở lượt 3.
  - 3 kết quả `search`: 557, 557, 307 ký tự. Kết quả thứ ba là **thông báo chặn**, vì luật "2 lần search liên tiếp không có URL mới" được tính cả bên trong một lượt gọi song song.
  - 9 biên nhận `fetch`: 228–242 ký tự mỗi cái, thay cho 22.491–23.277 ký tự mỗi trang ở Lab 1.
  - 9 kết quả `grep`: 3.584–6.411 ký tự, 6/9 bị cắt ở giới hạn 20 dòng.

## 2. Năm con số

Lệnh: `python tools/count_sections.py 20261222-005517-lab2-final --all`

| phần | lượt 4 | lượt 6 (cuối) | Lab 1 lượt cuối (13) |
|---|---:|---:|---:|
| system | 158 | 155 | 108 |
| tools | 518 | 507 | 108 |
| history | 1,021 | 2,224 | 1,440 |
| retrieved | 12,082 | 21,276 (87.5%) | 32,119 (94.8%) |
| current | 144 | 141 | 121 |
| **tổng** | 13,923 | 24,303 | 33,897 |

- `retrieved` vẫn là phần lớn nhất, nhưng giờ chỉ là những đoạn grep và read_file, không còn là nguyên trang. Hơn nữa nó chỉ bị gửi lại qua 2–3 lượt, thay vì 9–12 lượt như ở Lab 1.
- `tools` lớn gấp khoảng 5 lần Lab 1, vì có 6 tool với mô tả dài hơn. Phần này cố định nên được cache, không đáng lo.

## 3. Giá trị động trong system prompt

Không có. `prefix_check.py` cho cột `system` là `=` ở 5/5 cặp lượt, và phần dùng lại trung bình là **100.0%** (Lab 1 chỉ có 0.9%). Tên người dùng vẫn nằm trong system vì nó không đổi giữa các lượt (quyết định ở Bước 1).

## 4. Danh sách tool: lượt 1 so với lượt cuối

Lượt 1 và lượt 6 có cùng 6 tool, so byte-by-byte giống hệt nhau. Không có lượt nào cột `tools` báo `ĐỔI`. Việc hạn chế `search` nằm trong `run_tool()`, và thông báo chặn đã thật sự xuất hiện ở lượt 1 của run này.

## 5. Mục lớn nhất trong lịch sử

Tin `tool` dài nhất có 6.411 ký tự: kết quả `grep` trên `marlin_changelog.md`, bị cắt ở 20 dòng. Ở Lab 1 là 23.277 ký tự. Không tin `tool` nào vượt 8.000 ký tự ở cả 3 run (lớn nhất 6.411 / 6.411 / 6.393).

## 6. Mục tiêu đang nằm ở đâu

Ở lượt cuối, nhiệm vụ nằm ở `[1]`, và bản nhắc mục tiêu nằm ở `[36]` trên tổng 39 phần tử, tức cách cuối chỉ 2 phần tử. Lab 1 không có bản nhắc nào, và nhiệm vụ cách cuối khoảng 33.559 token.

Ở bản cuối, bản nhắc chỉ xuất hiện 1 lần (sau lượt 4), vì cả run chỉ có 5–6 lượt. Run ngắn như vậy thì "mục tiêu bị chôn" gần như không còn đất để xảy ra.

## 7. Cache

Lệnh: `python tools/usage_report.py 20261222-005517-lab2-final`

Tổng `prompt`: 66.503   |   `cached`: 36.155* (54.4%*)   |   `uncached`: 30.348*   |   `output`: 1.937
- Lượt 1–3 (936–2.459 token) không có trường cache, có thể vì nhỏ hơn ngưỡng cache ngầm của Gemini.
- Lượt 4: 5.7%. Lượt 5: 59.6%. Lượt 6: 88.0%.
- Từ Lab 2 Bước 1 đã biết rằng endpoint này chỉ trả trường `cached_tokens` khi trúng cache. Vì thế `n/a` của 13/13 lượt ở Lab 1 nghĩa là trượt cache ở mọi lượt.
- Tỉ lệ trúng cache thấp hơn Bước 2–3 (khoảng 83%). Nguyên nhân là run ngắn, và mỗi lượt nối thêm một khối mới lớn (9 kết quả grep hoặc read_file cùng lúc), mà khối mới thì chưa thể nằm trong cache. Tính theo số tuyệt đối, phần không trúng cache (30.348) vẫn thấp nhất trong mọi bước.

## So với Lab 1

| | Lab 1 (TB 3 run trọn vẹn) | Bản cuối (TB 3 run) |
|---|---:|---:|
| Số lượt | 16 | 5,7 |
| Tổng prompt | 290.985 | 54.366 (−81%) |
| Token không trúng cache | 290.985 | 27.048 (−91%) |
| Tin tool dài nhất | 23.277 ký tự | 6.411 ký tự |
| Đúng | 7–8/9 | 9/9 ở 3/3 run |
| Thời gian | 1m27s–2m35s (có lúc chờ 429) | 7–9 giây |
