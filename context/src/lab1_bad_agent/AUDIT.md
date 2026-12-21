# Audit agent Lab 1

Chạy agent: `python lab1_bad_agent/agent.py` (từ thư mục `context/src`), rồi điền từng mục dưới đây.
Mỗi mục ghi **con số hoặc bằng chứng** (dán vài dòng output), không ghi cảm tưởng.

- Run: `runs/20261220-215340-lab1-bad`
- Model: `gemini-3.5-flash-lite` (qua Gemini OpenAI-compatible endpoint)
- Số lượt: 13   Tổng chi phí: ước tính `~$0.0656` theo giá tham khảo OpenRouter (`208,805 × $0.30/1M` input + `1,170 × $2.50/1M` output = `$0.0626 + $0.0029`; giá gọi trực tiếp Google có thể khác và endpoint này không trả trường `cost`)

## 1. Ghi lại payload một lượt giữa cuộc hội thoại

Lệnh: `python tools/show_turn.py --turn <N>`

Lượt đã chọn: **7** (lượt ở giữa thực sự trên tổng 13 lượt; ban đầu xem lượt 3 nhưng lượt 3 chưa có `fetch`)
Nhận xét (payload gồm những gì, cái gì chiếm chỗ):
- **Payload lượt 7 gồm 4 phần** (tổng `prompt_tokens: 14,704`, `completion_tokens: 21`, `max_tokens: 4000`):
  - `SYSTEM`: `548` ký tự (có tên người dùng `Minh`, timestamp `2026-12-20T21:53:49`, và quy tắc làm việc).
  - `TOOLS`: 3 định nghĩa tool khai báo trong `agent.py` (mô tả + tham số gửi kèm trong payload để model biết cách gọi):
    - `search(query)`: Tìm các trang tài liệu liên quan, trả về danh sách URL kèm tiêu đề (`query`: từ khóa, ví dụ tên sản phẩm).
    - `fetch(url)`: Tải một trang tài liệu theo URL và trả về nguyên nội dung trang (`url`: URL đầy đủ lấy từ kết quả `search`).
    - `write_note(text)`: Ghi báo cáo cuối cùng ra file `notes.md` (`text`: nội dung báo cáo dạng markdown).
  - `MESSAGES`: 14 phần tử (gồm `[0] system`, `[1] user` `613` ký tự, 6 lượt gọi tool của `assistant` mỗi lượt `419–476` ký tự, 3 kết quả `search` ngắn `299–426` ký tự, và **3 kết quả `fetch` khổng lồ**: `[7]` `23,277`, `[9]` `22,491`, `[11]` `23,193` ký tự).
- **Cái gì chiếm chỗ ở lượt 7:**
  - Áp đảo tuyệt đối là **3 message kết quả `fetch` nguyên trang** (`[7]`, `[9]`, `[11]`: tổng `68,961` / `74,784` ký tự của messages + tools, tức **`92.2%`** theo ký tự). Con số `93.8%` ở bước 2 là phần token của cả nhóm `retrieved`, gồm 3 trang fetch **và** 3 kết quả search, nên lớn hơn một chút.
- **Phát hiện ẩn khi soi `show_turn.py --turn 3 --full` / `turn_03.request.json`:**
  - Một lời gọi tool rất ngắn như `search({"query":"Kestrel DB pricing"})` nhưng message `assistant` lại dài tới `419–474` ký tự. Nguyên nhân là Gemini tự gắn thêm trường **`extra_content.google.thought_signature`** (chuỗi base64 `224` ký tự mã hóa trạng thái suy luận nội bộ của model, cộng khung JSON lên tới ~280+ ký tự) vào mỗi `tool_call`. Vì `clean_message()` trong `llm.py` giữ nguyên mọi trường không rỗng của model trả về, phần dữ liệu ẩn mà cả ta lẫn code `agent.py` không hề viết này vẫn được gửi lặp lại trong lịch sử ở mọi lượt sau.
  - **Nhưng đây không phải phần thừa để cắt ở Lab 2.** Signature là lịch sử do model viết; Gemini cần nhận lại nguyên vẹn khi dùng function calling. Xoá nó là sửa lịch sử: model mất mạch suy luận, API có thể trả lỗi, và prefix cũng lệch. Harness phải giữ nguyên, giống quy tắc không sửa lịch sử của bài.

## 2. Năm con số

Lệnh: `python tools/count_sections.py --turn <N>` và `python tools/count_sections.py --all`

Bảng tại **lượt 7** (`prompt_tokens` thật: `14,704`) và đối chiếu **lượt 13** (`prompt_tokens` thật: `33,897`):

| phần | token (lượt 7) | % (lượt 7) | token (lượt 13) | % (lượt 13) |
|---|---:|---:|---:|---:|
| system | 108 | 0.7% | 108 | 0.3% |
| tools | 164 | 1.1% | 108 | 0.3% |
| history | 524 | 3.6% | 1,440 | 4.2% |
| retrieved | 13,788 | 93.8% | 32,119 | 94.8% |
| current | 121 | 0.8% | 121 | 0.4% |

- **Phần nào lớn nhất?**
  - **`retrieved`** (kết quả trả về từ các message `role: "tool"`) áp đảo hoàn toàn từ lượt 4 trở đi: `4,707 / 5,357` (`87.9%`) ở lượt 4 → `13,788 / 14,704` (`93.8%`) ở lượt 7 → `32,119 / 33,897` (`94.8%`) ở lượt 13.
- **Phần nào tăng nhanh nhất qua các lượt?**
  - **`retrieved`** tăng nhanh nhất: từ `0` (lượt 1) → `166` (lượt 3) → `4,707` (lượt 4) → `13,788` (lượt 7) → `32,119` (lượt 13); mỗi lần gọi `fetch` nhảy thêm khoảng `4.300–4.700` token và cộng dồn mãi trong cửa sổ.
  - Thứ hai là `history` (tăng đều từ `0` → `1,440` token theo số lượt `assistant` gọi tool).
- **Ghi chú thêm từ bảng `--all`:**
  - `system`, `tools`, `current` giảm số token *ước lượng* từ lượt 1 → 4 (`148 → 107`, `226 → 163`, `166 → 120`) là do `count_sections.py` chia `prompt_tokens` thật theo tỉ lệ ký tự khi `retrieved` (nội dung tiếng Anh nén ít token/ký tự hơn tiếng Việt) chiếm đa số, không phải do `system` tự ngắn đi.
  - Tại **lượt 11**, cột `tools` tụt đột ngột từ `164` xuống `106` token (dấu hiệu bỏ bớt tool sau lượt 10).

## 3. Giá trị động trong system prompt

So system prompt của hai lượt liền nhau (`show_turn.py --turn 1` và `--turn 2`).
Những chỗ khác nhau giữa hai lượt:
- Dòng 2 thay đổi timestamp theo từng giây (do `build_system_prompt()` gọi `datetime.now()` lại ở mỗi lượt):
  - Lượt 1: `Thời điểm hiện tại: 2026-12-20T21:53:40`
  - Lượt 2: `Thời điểm hiện tại: 2026-12-20T21:53:41`
  - (Lượt 3: `Thời điểm hiện tại: 2026-12-20T21:53:42`)
- Vì prompt cache khớp tiền tố tuyệt đối từ đầu xuống cuối, chỉ khác 1 chữ số giây ngay đầu `SYSTEM` cũng phá vỡ toàn bộ cache của tất cả các lượt sau.
- **Đo bằng `python tools/prefix_check.py`:** ở cả 12/12 cặp lượt, cột `system` là `ĐỔI` và ký tự lệch đầu tiên nằm ở vị trí `87–90`, tức ngay chữ số giây của timestamp (`--detail 10`: `...21:53:5[[4` so với `...21:53:5[[6`). Phần request lượt trước dùng lại được trung bình chỉ **`0.9%`**, dù cột `msgs giữ` cho thấy lịch sử messages còn nguyên ở mọi cặp (`1/1` … `23/23`): toàn bộ hỏng hóc nằm ở phần đầu, không phải ở lịch sử.

Những chỗ không đổi giữa các lượt nhưng vẫn không nên nằm ở system prompt (vì sao):
- Tên người dùng `Minh` (dòng 1: `Bạn là trợ lý nghiên cứu sản phẩm cá nhân của Minh.` và dòng 3: `Người dùng: Minh`).
- **Vì sao:** Trong một phiên chạy nó không đổi, nhưng giữa các người dùng khác nhau (hoặc phiên khác nhau) giá trị này thay đổi ngay từ dòng đầu → không thể dùng chung prompt cache của system prompt và định nghĩa tool giữa nhiều người dùng. Thông tin theo từng người dùng/phiên nên đẩy xuống phần `messages` (ví dụ tin nhắn `user`), chỉ giữ trong system prompt những chỉ dẫn cố định dùng chung cho mọi lần gọi.

## 4. Danh sách tool: lượt 1 so với lượt cuối

Lượt 1: `3` tool — `search, fetch, write_note` (giữ nguyên tới lượt 10)
Lượt cuối (lượt 13): `2` tool — `fetch, write_note`
Thay đổi ở lượt nào? Bắt đầu từ **lượt 11** (`tools_for_turn()` trong `agent.py` bỏ tool `search` khi `turn > 10`; khớp với bảng Bước 2 khi cột `tools` tụt từ `164` xuống `106` token ở lượt 11).
Hậu quả với cache là gì?
- Trên Gemini (implicit caching) cũng như các API dùng prefix caching nói chung, định nghĩa `tools` và `system` nằm ở phần đầu (prefix) trước mảng `messages`. Khi danh sách `tools` bị thay đổi ở lượt 11, **phần prefix bị sai lệch** → **phá vỡ cache của toàn bộ ~24K token `messages` phía sau**, buộc model phải xử lý lại từ đầu kể cả khi đã sửa lỗi timestamp trong `system` *(trên các hệ thống xếp `tools` trước cả `system` như Anthropic thì còn mất luôn cache của `system`)*.
- **Đo bằng `prefix_check.py`:** cột `tools` chỉ báo `ĐỔI` ở đúng cặp `10->11`. Ở run này thay đổi đó bị che, vì chỗ lệch đầu tiên đã nằm ở timestamp trong `system` (Gemini ghép theo thứ tự system → tools → messages). Nó chỉ lộ ra thành chỗ lệch đầu tiên sau khi bỏ timestamp.
- Cách sửa đúng ở Lab 2: giữ danh sách `tools` cố định từ đầu đến cuối; nếu muốn hạn chế gọi `search` thì chặn ở hàm thực thi `run_tool()` và trả về thông báo từ chối thay vì xóa tool khỏi định nghĩa.

## 5. Mục lớn nhất trong lịch sử

Message số `[7]`, role `tool`, `23,277` ký tự (khoảng `~4,500–4,600` token — đối chiếu lượt 3 → 4 khi thêm trang này thì `retrieved` nhảy từ `166` lên `4,707` token).
- Các trang `fetch` khác cũng tương đương (`[11]` `23,193`, `[21]` `23,151`, `[23]` `23,100`, `[15]` `22,877`, `[17]` `22,705`, `[9]` `22,491` ký tự) — tất cả nằm nguyên trong lịch sử và bị gửi lặp lại ở mọi lượt sau.
- Model thật sự cần bao nhiêu phần trong đó để trả lời? Chỉ cần **1 câu (~100 ký tự, khoảng 20–25 token)** chứa giá gói Pro nằm giữa trang — tức **dưới 0,5%** dung lượng message; hơn **99,5%** còn lại là chữ độn kỹ thuật và số gây nhiễu.

## 6. Mục tiêu đang nằm ở đâu

Vị trí của nhiệm vụ trong mảng `messages` ở lượt cuối (lượt 13): message số `[1]` trên tổng `26` message (ngay sau `[0] system`, phía sau nó còn 24 message `[2]`–`[25]`).
Có khoảng **`33,559` token** (`history: 1,440` + `retrieved: 32,119`, chiếm `99.0%` tổng `33,897` prompt tokens) nằm giữa nhiệm vụ và đuôi cửa sổ.
- **Giả thuyết về nguyên nhân bỏ sót 2 trang `docs/limits` của Marlin và Osprey** *(một lần chạy không đủ tách bạch 2 giả thuyết này)*:
  1. *Giả thuyết 1 (mục tiêu bị chôn):* nhiệm vụ nằm quá xa đuôi cửa sổ (>33K token phía sau) nên model quên yêu cầu đọc đủ 3 trang mỗi sản phẩm.
  2. *Giả thuyết 2 (bị đánh lừa bởi câu gây nhiễu):* trong trang `changelog` và `pricing` đã đọc có câu gây nhiễu `"The Pro tier raises the vector limit to 5/20 million..."`, nên model tưởng mình đã có đáp án giới hạn vector và chủ động dừng tìm.

## 7. Cache

Lệnh: `python tools/usage_report.py`

Tổng `prompt`: `208,805`   |   Tổng `cached`: **`n/a`**   |   `hit%`: **`n/a`**   |   `output`: `1,170`   |   `cost`: `-`
- **Phần ĐÃ ĐO được từ run này:**
  - `prefix_check.py`: dùng lại được trung bình **`0.9%`** request lượt trước (cao nhất `4.5%` ở cặp `1->2`, rồi giảm dần về `0.1%` khi lịch sử phình to), chỗ lệch luôn ở timestamp. Đây là bằng chứng đo được rằng phía agent **không đủ điều kiện** để được cache, bất kể nhà cung cấp có báo số hay không.
  - Cả **13/13 lượt** đều báo **`n/a`** (trước khi sửa `usage_report.py` từng hiển thị nhầm `0 / 0.0%`).
  - Lý do: response của Gemini qua endpoint OpenAI-compatible chỉ trả đúng 3 trường (`prompt_tokens`, `completion_tokens`, `total_tokens`), **không có trường `prompt_tokens_details.cached_tokens`** — nên **không thể kết luận trúng hay trượt cache từ run này**.
  - Run này cũng chưa phân biệt được hai khả năng: endpoint *không bao giờ* báo cache, hay chỉ báo *khi trúng* (số > 0). Vì prefix lệch ở mọi lượt nên không lượt nào có thể trúng. Nếu sang Lab 2, sau khi sửa, trường này xuất hiện, thì đó là khả năng thứ hai.
- **Phần SUY RA (số token cache thật chưa đo được trên endpoint này; muốn có thì gọi cùng model qua OpenRouter, hoặc dùng Gemini Native API trả `cachedContentTokenCount`):**
  1. **Bước 3:** `datetime.now()` đổi từng giây ngay dòng 2 của `SYSTEM` (`:40`, `:41`, `:42`... `:03`) làm đổi tiền tố ở mọi lượt → không thể tái sử dụng prefix cache.
  2. **Bước 4:** xóa `search` khỏi `TOOLS` ở lượt 11 làm đổi phần định nghĩa `tools` ở prefix → phá cache toàn bộ ~24K token lịch sử phía sau.

## Kết luận

**Các thay đổi sẽ làm ở Lab 2:**

*Nhóm tiết kiệm token / chi phí (xếp theo mức tiết kiệm dự kiến):*
1. **Không nhét nguyên trang `fetch` vào lịch sử (lưu ra disk + đọc theo đoạn/tìm kiếm):** Tiết kiệm lớn nhất. Hiện `retrieved` chiếm `93.8%` cửa sổ ở lượt 7 (`13,788 / 14,704` token) và `94.8%` ở lượt 13 (`32,119 / 33,897` token), cộng dồn gần `209K` prompt tokens dù mỗi trang chỉ có ~1 câu dữ kiện thật (<0,5%). Lưu file ra disk rồi cung cấp tool `grep` / `read_file` giúp cắt mạnh tổng `prompt_tokens` đồng thời loại bỏ chữ nhiễu gây nhầm lẫn.
2. **Cố định phần đầu (prefix: `system` và `tools`) để ăn prompt cache:** Bỏ `datetime.now()` và tên người dùng `Minh` khỏi `SYSTEM` (đẩy xuống `messages`); giữ cố định đủ 3 tool từ lượt 1 đến cuối (chặn trong `run_tool()` và trả về thông báo từ chối thay vì xóa khỏi `TOOLS`).

*Nhóm cải thiện chất lượng (không nhằm tiết kiệm token):*
3. **Nhắc lại mục tiêu ở đuôi lịch sử sau mỗi 3–5 bước:** Nối thêm một dòng nhắc ngắn (không xóa bản nhắc cũ để không phá cache) giúp giữ mục tiêu gần đuôi cửa sổ, giảm nguy cơ bỏ sót yêu cầu.

**Câu trả lời cuối của agent có đúng không?** **SAI 2/9 dữ kiện** (chỉ đúng bảng giá Pro, trạng thái Hybrid Search và khuyến nghị chọn **Kestrel DB**):
- **Kestrel DB:** Giá Pro `$49` (đúng, cập nhật từ `$39` trong changelog), Free `100,000` vector (đúng), Hybrid search `GA` (đúng).
- **Marlin Vector:** Giá Pro `$59` (đúng), Hybrid search `Public Beta` (đúng), nhưng **SAI số vector gói Free**: agent ghi `5.000.000` (bị lừa bởi câu gây nhiễu của **gói Pro** trong `changelog` vì chưa từng `fetch` trang `https://marlin.example/docs/limits`!). Đáp án đúng trong `fake_web.py`: **`250,000`**.
- **Osprey Index:** Giá Pro `$45` (đúng), Hybrid search `Chưa có` (đúng), nhưng **SAI số vector gói Free**: agent ghi `20.000.000` (cũng lấy nhầm số gây nhiễu của **gói Pro** trong `changelog` vì bỏ sót chưa `fetch` trang `https://osprey.example/docs/limits`!). Đáp án đúng trong `fake_web.py`: **`50,000`**.
