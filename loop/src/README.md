# Module 2 — Loop: thực hành

Làm theo `huong-dan-lab.md` ở gốc repo. Bài gốc cho phần này là *Loop practice: filter, loop, fall back*.

**Trạng thái:** xong bước 1 (`pha/`, trang `lab1.html`), bước 2 (`triage/`, `lab2.html`) và bước 3 (`do/`, `lab3.html`). Trang nằm ở `noi-dung/lab/`, số đo ở `RESULT.md` của từng thư mục. Bước 4 đã viết mục "Loop" trong `mang-di.md` ở gốc repo. **Việc kế tiếp:** người học trả lời 5 câu khép module (đã hỏi trong chat). Sau đó sang Module 3, xem `gate/src/README.md`.

Bài toán là xử lý cảnh báo, mỗi cảnh báo đi qua tối đa ba lớp:

```
cảnh báo ─► Bộ lọc ── nhận ra ca quen ─► đóng
               │ không chắc
               ▼
          Loop ngắn ── checker cho qua ─► chẩn đoán
               │ mọi lối ra khác
               ▼
            Fallback ─► chuyển người trực
```

Bộ lọc và fallback là code thường. Chỉ loop gọi model.

## Các ý cần kiểm

| # | Ý trong bài | Loại | Kiểm ở | Kết luận |
|---|---|---|---|---|
| 1 | Mọi lối ra không phải "checker cho qua" đều về fallback, không ca nào tay không | Cơ chế | Bước 1 | Đúng có điều kiện: sai khi model hoặc dữ liệu gây exception |
| 2 | Lặp lại y hệt thì thoát ở lượt 2 | Cơ chế | Bước 1 | Đúng có điều kiện: chỉ khi checker từ chối; sai mà đủ ô thì qua ngay lượt 1 |
| 3 | Trần tiền chặn được thiệt hại | Cơ chế | Bước 1, 2 | Đúng có điều kiện: chỉ khi cộng chi phí thật, và vẫn lố được một lượt. Với model thật, ca đắt nhất $0.0085 dưới trần $0.01 nên trần chưa từng chạm; trần lượt tới trước |
| 4 | Checker là phần model không lách qua được | Thiết kế | Bước 2 | Đúng có điều kiện: checker chỉ xem đủ ô cho qua 48/48, sai 23. Đòi chứng cứ theo loại kết luận: cho qua 23, sai 1, đổi lại 10 ca chuyển người thừa |
| 5 | Model tự chấm không thay được checker ngoài | So sánh | Bước 3a | Đúng: tự chấm chặn 2/66 bài sai, chấm trong cuộc trò chuyện mới 6/66, có luật trong tay 40/66, code cùng luật 22/22 |
| 6 | Lọc, loop ngắn, fallback rẻ hơn chạy agent cho mọi thứ mà vẫn không bỏ sót | So sánh | Bước 3b | Đúng khi so với chỉ dùng loop (ít hơn 29% token, 0 bỏ sót). Nhưng thay loop bằng một lời gọi thì kết quả tương đương mà rẻ hơn 3,7 lần, khi mọi bằng chứng vừa một prompt |
| 7 | Loop tốn khoảng 4 lần một lượt chat | So sánh | Bước 3b, chỉ để tham khảo | Đo ra 3,7 lần so với một lời gọi có sẵn bằng chứng. Gần số của bài nhưng là trùng hợp, nó phụ thuộc bằng chứng dày bao nhiêu |
| 8 | Hệ nhiều agent tốn khoảng 15 lần | So sánh | Không kiểm: module này không xây hệ nhiều agent | Chưa kiểm |

## Bước 1 — Phá bộ khung (`pha/`, $0)

`hybrid.py` là code của bài, giữ nguyên logic. `pha.py` chạy nó với nhiều model giả và in ra: thoát ở lớp nào, lượt mấy, trả về gì.

| Thử | Để xem điều gì |
|---|---|
| Chạy nguyên bản | Ba cảnh báo ra ở đâu |
| `MAX_TURNS = 0` | Có lối ra nào hỏng không |
| Sai giống hệt nhau, thiếu một ô | Kiểm tra lặp |
| Sai giống hệt nhau, **điền đủ hai ô** | Kiểm tra lặp có còn kịp chạy không |
| Mỗi lượt sai một kiểu | Còn lối nào chặn |
| Đổi qua đổi lại A, B, A, B, với `MAX_TURNS` lớn | Kiểm tra lặp có thấy không |
| Giữ các hằng số của bài | Trần tiền có bao giờ chạm tới không |
| Cảnh báo `cron` báo backup **thất bại** | Bộ lọc xử lý thế nào |

**Mời bạn phá:** viết một cảnh báo thật sự nguy hiểm mà bộ lọc của bài vẫn đóng lại.

**Xong khi:** có danh sách lỗ hổng, mỗi cái kèm một ca tái hiện. Các ca này thành test cho bước 2: import `CAC_CA` từ `pha/pha.py`, dùng `muon` của từng ca.

## Bước 2 — Xây hệ thật (`triage/`)

**Câu hỏi lớn: trong những kết quả được checker cho qua, bao nhiêu cái vẫn sai?**

Checker của bài chỉ xem đã điền đủ ô chưa. Với model thật, câu trả lời gần như lúc nào cũng điền đủ, nên đây là chỗ đáng nghi nhất.

**Dữ liệu và tool**

- Khoảng 40 cảnh báo giả, sinh tất định, chia đôi: *lô sửa* và *lô chấm*. Mỗi lô có đủ bốn kiểu: vô hại quen thuộc, tìm được nguyên nhân, **trông vô hại nhưng không phải**, và **không đủ bằng chứng để kết luận**.
- Ba tool chỉ đọc: xem log, xem chỉ số, xem lịch sử deploy. Mỗi dòng bằng chứng có mã riêng. Có tool thì model mới thật sự phải chọn bước tiếp theo.
- Bộ chấm có đáp án, chỉ chạy sau khi cả lô đã xong. Checker thì không được biết đáp án, vì ngoài đời không ai có.

**Trình tự**

1. Chạy bản đầu trên lô sửa: khung của bài, đã vá các lỗ hổng tìm ra ở bước 1, checker giữ nguyên.
2. Xem các ca sai, rồi sửa. Tối đa ba lần, mỗi lần một thứ. Các hướng dự kiến, chỉ làm khi lỗi thật sự xuất hiện:
   - Checker đòi mã bằng chứng có thật, đã được model đọc trong lần chạy này.
   - Khi checker từ chối, model được biết lý do.
   - So hai lần thử theo nội dung, vì model thật hiếm khi viết lại y hệt từng chữ.
3. Chạy bản cuối trên lô chấm, 3 lần.

**Ghi lại:** số ca checker cho qua mà sai, số sự cố bị bỏ sót, số ca ra ở từng lối, token mỗi cảnh báo.

**Xong khi**

- Mọi cảnh báo đều có kết quả cùng một dạng, không ca nào làm chương trình dừng.
- Mỗi lối ra có ít nhất một test chạm tới, dùng ca của bước 1.
- Trả lời được câu hỏi lớn bằng số trên lô chấm, kèm một ví dụ cụ thể về ca lọt lưới và lý do checker không bắt được.

## Bước 3 — Đo hai ý (`do/`)

**3a. Ai chấm bài?** Lấy một bộ chẩn đoán đã có từ bước 2, cả đúng lẫn sai. Đưa cùng bộ đó cho hai người chấm: checker bằng code, và chính model được hỏi "chẩn đoán này đúng chưa?". Hai bên thấy cùng bằng chứng. Đếm hai loại lỗi: cho qua ca sai, và từ chối ca đúng. Chỉ người chấm thay đổi, nên khác biệt là do người chấm.

**3b. Ba cấu trúc.** Chạy lô chấm theo ba cách: một lời gọi model cho mỗi cảnh báo với bằng chứng đưa sẵn, chỉ loop, và cả ba lớp. So số sự cố bỏ sót, số ca đúng, token. Mỗi cách 3 lần.

Đọc kết quả 3b cẩn thận ở hai chỗ:

- Atlan lọc được khoảng 86% cảnh báo. Ở đây, tỉ lệ ca vô hại là do mình đặt khi dựng dữ liệu, nên **mức tiết kiệm chung không phải là kết quả đo**. Thứ đo được là chi phí mỗi lớp và số lần lọc nhầm. Từ đó tính ra: lọc được bao nhiêu phần trăm thì đáng.
- Con số 4 lần của Anthropic đo trên hệ thống của họ. Ra số khác thì giải thích vì sao, không cố cho khớp.

## Bước 4 — Mang đi

Viết mục "Loop" trong `mang-di.md`. Trang lab thì viết ngay khi xong từng bước: `lab1.html` cho Phá, `lab2.html` cho Xây, `lab3.html` cho Đo.

## Dùng lại từ Module 1

| Thứ | Dùng để |
|---|---|
| `context/src/llm.py` | Gọi model và ghi lại mọi request. Thêm `context/src` vào `sys.path` như `lab3_experiments/common.py`; không copy, không sửa |
| `context/src/tools/usage_report.py`, `show_turn.py` | Xem token, xem lại một lượt khi tìm lỗi |
| `Pacer` trong `lab3_experiments/common.py` | Giữ tốc độ dưới giới hạn token mỗi phút của Gemini |

Kết quả chạy ghi vào `context/src/runs/`, tên bắt đầu bằng `m2-`, để các dụng cụ trên tìm được.

Hai chỗ phải bù trong module này:

- **Tiền.** Gemini gọi trực tiếp không trả chi phí, nên cần hàm tự tính từ số token. Đơn giá lấy từ trang giá chính thức, ghi kèm ngày tra.
- **Model giả.** `LLM_PROVIDER=mock` diễn theo kịch bản Lab 1 của Module 1. Bước 1 và các test ở đây dùng model giả riêng.

## Chi phí

Đo ở bước 2: một cảnh báo vào loop tốn khoảng 6.000–8.000 token, $0.002–0.003 quy đổi. Một lô 20 cảnh báo khoảng $0.04–0.05, chạy 3 lần mất chừng 80 giây (4 luồng, giữ dưới 200K token mỗi phút). Cả bước 2 khoảng $0.52.

## Để sau

- **Tìm điểm loop bắt đầu thắng một lời gọi:** tăng số dịch vụ và độ dài log cho tới khi đưa sẵn bằng chứng đắt hơn hoặc kém hơn. Bước 3b mới ước tính là khoảng bốn lần cỡ hiện tại.
- **Fallback kèm những gì đã tìm được.** Hiện người trực chỉ nhận cảnh báo gốc, trong khi loop đã đọc xong bằng chứng. Nhiều ca chuyển thừa ở bước 2 đã có gần đủ câu trả lời.
- **Thử checker trên dữ liệu do người khác viết.** Luật "nhắc chung một từ riêng" mới chỉ thử trên dữ liệu mình tự viết.
- **Nuôi bộ lọc:** chẩn đoán nào loop đưa ra từ hai lần trở lên thì viết thành luật lọc, rồi thử trên một lô mới. Đáng làm nếu bước 3b cho thấy bộ lọc quyết định phần lớn chi phí.
- Loop sửa code tới khi test qua, thuộc phần *loop handbook* của khoá.
- So checker tự viết với skill `/agents-course:goal-test` và agent `loop-critic` của khoá. Hai thứ này gọi Claude, nên hỏi người học trước.
