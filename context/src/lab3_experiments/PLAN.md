# Lab 3 — Kế hoạch

Ba thí nghiệm nhỏ, mỗi cái kiểm một câu của bài học bằng số đo của chính bạn. Khác Lab 2: không sửa agent, chỉ đặt một câu hỏi, đoán trước, chạy, rồi so.

Quy trình cho mỗi thí nghiệm:

1. Đọc phần "Câu hỏi" dưới đây, **ghi dự đoán vào `RESULT.md` trước khi chạy**.
2. Chạy thử bằng mock để xem bảng in ra trông thế nào: `LLM_PROVIDER=mock python lab3_experiments/<script>.py`.
3. Chạy thật trên Gemini, chép bảng vào `RESULT.md`.
4. So với dự đoán. Chỗ nào lệch thì ghi lại vì sao bạn nghĩ nó lệch, và đó là giả thuyết hay đã có số chứng minh.

Lệnh chạy từ `context/src`. Mọi run nằm trong `runs/`, dùng được `tools/usage_report.py` và `tools/prefix_check.py` như Lab 2.

## Thí nghiệm 1 — `needle.py`: fact bị chôn

**Bài học nói:** model chú ý tốt nhất ở đầu và cuối context, kém nhất ở giữa (đường cong chữ U). Model mới làm phẳng đường cong nhưng chưa xoá được. Vì vậy mục tiêu được nhắc lại ở **đuôi** (đúng cái bạn làm ở Lab 2 bước 3).

**Dữ liệu:** log chat giả của một đội vận hành, ~1.600 dòng (~30K token), chia vào 20 cặp tin nhắn user/assistant. Fact cần tìm: `the archive unlock code for Project Heron is 7341-KQ`. Fact nhiễu (tuỳ chọn, tối đa 4): cùng kiểu câu nhưng khác dự án (Heather, Herald), khác loại mã (vault), hoặc bản staging.

**Chấm:** `đúng` (chỉ có 7341-KQ), `nhầm nhiễu` (trả mã của fact nhiễu), `lẫn nhiễu` (cả hai), `không thấy` (NOT FOUND), `sai`.

**Các bước:**

| Bước | Lệnh | Token ước tính |
|---|---|---|
| 1a. Bản README | `python lab3_experiments/needle.py` | ~62K ước tính; thực tế ~104K (token thật gấp ~1,7 lần ước tính 4 ký tự/token) |
| 1b. Nếu 1a đúng cả hai: thêm nhiễu, lặp 3 lần | `python lab3_experiments/needle.py --distractors 4 --trials 3` | ~190K |
| 1c. Nếu vẫn không thấy hiệu ứng: quét vị trí, dài gấp đôi | `python lab3_experiments/needle.py --distractors 4 --trials 3 --positions 0,0.25,0.5,0.75,1,last --tokens 60000` | ~1,1M, khoảng 6–7 phút vì Pacer chờ |

**Câu hỏi cần đoán trước:**
- Q1. Ở bước 1a, vị trí `0.5` và `last` có đúng không?
- Q2. Fact nhiễu làm hỏng vị trí nào nhiều nhất? Hỏng theo kiểu nào (nhầm sang mã khác, hay không thấy)?
- Q3. Nếu không thấy hiệu ứng nào, bạn sẽ kết luận gì, và kết luận đó có mâu thuẫn với việc thêm dòng nhắc mục tiêu ở Lab 2 không?

**Lưu ý:** cùng một log cho mọi vị trí, nên Gemini có thể cache phần log nằm trước fact. Cache không đổi câu trả lời, chỉ đổi giá; cột `cached` chỉ để tham khảo.

## Thí nghiệm 2 — `cache_probe.py`: dấu thời gian phá cache

**Bài học nói:** cache là khớp **từng byte từ đầu**. Một dấu thời gian ở đầu system prompt làm mọi request khác nhau ngay từ byte đầu tiên, nên không bao giờ được cache. Cách sửa: đưa giá trị động xuống cuối (tin nhắn user).

**Dữ liệu:** một "sổ tay vận hành" giả, cố định, ~7K token, làm system prompt. Bốn biến thể, mỗi cái gửi 2 lần:

| Biến thể | Thay đổi |
|---|---|
| `same` | Không đổi gì |
| `ts_start` | `Current time: …` (tới micro giây) ở **đầu** system |
| `ts_end` | Dấu thời gian ở **cuối** system |
| `ts_user` | System giữ nguyên, dấu thời gian trong tin user |

**Các bước:**

| Bước | Lệnh | Token ước tính |
|---|---|---|
| 2a. Bốn biến thể | `python lab3_experiments/cache_probe.py` | ~60K |
| 2b. Xem byte khác đầu tiên | `python tools/prefix_check.py <run>` | 0 |
| 2c. Prefix ngắn (câu tự kiểm số 4 của bài 1) | `python lab3_experiments/cache_probe.py --size 600 --variants same --repeat 3` | ~3K |
| 2d. Nếu `same` lần 2 không có cache: lặp nhiều hơn, chờ lâu hơn | `python lab3_experiments/cache_probe.py --variants same --repeat 4 --gap 10` | ~30K |

**Câu hỏi cần đoán trước:**
- Q4. Với từng biến thể (lần 2), `cached` là khoảng bao nhiêu: 0, gần hết, hay một phần?
- Q5. `ts_end` và `ts_user` khác nhau thế nào về số cache, dù cả hai đều "đưa dấu thời gian xuống sau"?
- Q6. Ở bước 2c, prefix ~600 token có được cache không? Ngưỡng của Gemini bạn đoán là bao nhiêu? (Lab 2 có gợi ý: lượt trúng đầu tiên đều sau một lượt ≥ ~4K token, nhưng đó mới là giả thuyết.)

**Lưu ý:** cache ngầm của Gemini không bảo đảm. Một lần `-` (thiếu trường = trượt) chưa đủ để kết luận; nếu `same` cũng trượt thì làm bước 2d trước khi so các biến thể khác.

## Thí nghiệm 3 — `subagent.py`: tường lửa context

**Bài học nói:** giao việc đọc nhiều cho một subagent (một lời gọi có context riêng), cửa sổ chính chỉ nhận về bản tóm tắt. Context chính nhỏ đi rất nhiều; cái giá là thông tin chỉ còn những gì subagent chọn giữ lại.

**Dữ liệu:** 50 báo cáo sự cố giả (`data/incidents/inc-1001.md` …, mỗi file ~770 token, tổng ~38K token). 5 câu hỏi có đáp án biết trước, ba loại:

| Câu | Loại | Cần gì |
|---|---|---|
| 1 | tổng hợp | Dịch vụ có tổng downtime lớn nhất và tổng phút |
| 2 | đếm | Số sự cố do chứng chỉ hết hạn |
| 3 | chi tiết | Người chỉ huy của sự cố sửa ở bản 3.14.2 (nằm trong một đoạn văn của một file) |
| 4 | chi tiết | Mã sự cố nhắc tới region ap-southeast-7 (một dòng trong timeline của một file) |
| 5 | tổng hợp | Tổng downtime của các sự cố SEV1 |

Ba cách:

| Cách | Cửa sổ chính thấy gì |
|---|---|
| `direct` | Cả 50 file + câu hỏi |
| `generic` | Một trang tóm tắt chung chung (subagent **không** biết câu hỏi) + câu hỏi |
| `focused` | Một trang do subagent **biết câu hỏi** viết, được dặn giữ đúng số, tên, mã + câu hỏi |

**Các bước:**

| Bước | Lệnh | Token ước tính |
|---|---|---|
| 3a. Ba cách | `python lab3_experiments/subagent.py` | ~120K |
| 3b. Đọc bản tóm tắt | mở `runs/<run>/subagent_summary.md` của generic và focused | 0 |
| 3c. (Tuỳ chọn) Lặp lại để xem có ổn định không | chạy lại 3a | ~120K |

**Câu hỏi cần đoán trước:**
- Q7. Context cửa sổ chính của mỗi cách khoảng bao nhiêu token?
- Q8. Điểm của mỗi cách (x/5)? Câu nào `generic` sẽ trượt?
- Q9. `direct` có được 5/5 không? Nếu không thì trượt câu loại nào, và điều đó nói gì về việc "đọc thẳng" cũng có giá?
- Q10. Tổng token input (chính + subagent) của `focused` so với `direct`: subagent có làm **tiết kiệm** token không, hay chỉ **dời** token sang chỗ khác?

## Ngân sách

Cả ba bước "a" ≈ 240K token input. Pacer trong `common.py` giữ dưới 200K/phút nên script tự chờ khi cần. Bước 1c là phần nặng nhất (~1,1M), chỉ làm khi 1a và 1b chưa cho thấy gì.
