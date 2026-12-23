# Module 2 — Loop: kế hoạch thực hành

> **Trạng thái: mới là đề xuất, chưa có code.** Đọc xong `../noi-dung/index.html` rồi quay lại đây, chốt mục "Cần bạn chốt" ở cuối, sau đó mới dựng.

Thực hành theo bài *Loop practice: filter, loop, fall back*. Bài toán là **phân loại cảnh báo (alert triage)**: mỗi cảnh báo đi qua ba lớp.

```
cảnh báo → bộ lọc (code thường) → loop ngắn (model) → fallback (code thường)
              rẻ, bắt ca quen       phần còn lại         mọi ca loop không đóng được
```

Cuối module, bạn trả lời được bằng số của chính mình:

1. Loop thoát ở lối nào, và có lối nào làm rơi mất kết quả không?
2. Checker bắt được lỗi gì, và để lọt lỗi gì?
3. So với đưa hết cho model, cách kết hợp ba lớp tiết kiệm bao nhiêu, và mất gì về chất lượng?

## Lộ trình

| Lab | Làm gì | Claude | Bạn | Gọi model? |
|---|---|---|---|---|
| 1 | Mổ xẻ bộ khung của bài bằng model giả | Chép code của bài, viết các model giả và bảng ghi lối ra | Dự đoán, chạy, giải thích, vá | Không, $0 |
| 2 | Xây bộ triage thật | Dữ liệu cảnh báo, tool giả, bộ chấm điểm, dụng cụ đo | **Thiết kế** bộ lọc, checker, luật dừng, ngân sách, fallback | Có |
| 3 | Ba thí nghiệm có đối chứng | Khung chạy và bảng so sánh | Dự đoán, chạy, kết luận | Có |

Cách chia giống Module 1: dữ liệu và dụng cụ đo là giàn giáo nên Claude dựng. Bốn phần của loop là thứ cần học nên bạn quyết định. Ở Lab 2, bạn viết quyết định vào `PLAN.md` trước; tự code hay nhờ Claude code theo đúng quyết định đó đều được.

Quy trình mỗi bước: **ghi dự đoán vào `RESULT.md` → chạy → chép số → giải thích chỗ lệch**, và nói rõ đó là giả thuyết hay đã có số chứng minh.

## Dùng lại từ Module 1

| Thứ | Dùng thế nào |
|---|---|
| `context/src/llm.py` | `Run`, `Run.chat()`, `normalize_usage()`. Thêm `context/src` vào `sys.path` như `lab3_experiments/common.py` đã làm; không copy, không sửa |
| `context/src/tools/usage_report.py` | Tổng token của từng run, so nhiều run |
| `context/src/tools/show_turn.py` | Đọc lại đúng request của một lượt khi chẩn đoán sai |
| `context/src/tools/count_sections.py` | Xem lịch sử hay kết quả tool đang phình |
| `context/src/tools/prefix_check.py` | Chỉ có nghĩa giữa các lượt của **cùng một cảnh báo** |
| `Pacer` trong `lab3_experiments/common.py` | Giữ tốc độ dưới trần token mỗi phút của Gemini |

Run được ghi vào `context/src/runs/` với tên bắt đầu bằng `m2-`, vì các dụng cụ tìm run theo tên trong thư mục đó. Nhờ vậy không phải sửa gì ở Module 1.

Hai chỗ `llm.py` chưa đủ cho module này, sẽ bù trong `loop/src/`:

- **Trần tiền.** `MAX_RUN_COST_USD` chỉ chặn được khi nhà cung cấp trả `cost`, mà Gemini gọi trực tiếp thì không trả. Cần một hàm `spent()` tự tính từ số token nhân đơn giá. Đơn giá bạn lấy từ trang giá chính thức và ghi kèm ngày tra.
- **Model giả.** `LLM_PROVIDER=mock` diễn theo kịch bản của Lab 1 cũ, chỉ dùng để thử đường ống. Lab 1 dưới đây có model giả riêng.

## Lab 1 — Mổ xẻ bộ khung (khoảng 45 phút, $0)

Code của bài chạy được ngay nhưng dùng model giả. Vì mọi thứ đều tất định, đây là lúc rẻ nhất để hiểu các lối ra.

**Claude dựng:** `lab1_skeleton/hybrid.py` (code của bài, giữ nguyên logic, chỉ ghi thêm lối ra của từng cảnh báo) và vài model giả thay cho `model_next_step`.

**Bạn làm.** Ghi dự đoán trước cho từng dòng:

| # | Thay đổi | Câu hỏi |
|---|---|---|
| 1a | Không đổi gì | Mỗi cảnh báo ra ở lớp nào, sau mấy lượt? |
| 1b | `MAX_TURNS = 0` | Mọi cảnh báo không bị lọc có vào fallback không, hay có chỗ nào hỏng? |
| 1c | Model luôn trả về **cùng một câu trả lời sai** | Bài nói spin check phải thoát ở lượt 2. Điều đó đúng với *mọi* câu trả lời sai không? Thử một câu sai để trống `cause`, rồi một câu sai điền đủ cả hai trường |
| 1d | Model mỗi lượt sai một kiểu khác | Lối ra nào bắt nó? |
| 1e | Giữ nguyên các hằng số của bài | Lối ra vì hết tiền có bao giờ xảy ra không? Tính tay trước |
| 1f | Thêm cảnh báo thứ tư mà bộ lọc bắt được | Cả lô gọi model mấy lần? |
| 1g | Thêm một cảnh báo từ `cron` báo việc **thất bại** | Bộ lọc xử lý thế nào? Bạn có muốn vậy không? |

1a–1c và 1f lấy từ phần "Prove it to yourself" của bài; 1d, 1e, 1g là phần thêm.

**Đạt khi:** bạn giải thích được lối ra của từng dòng, và liệt kê được những điểm yếu của bộ khung mà Lab 2 phải sửa.

## Lab 2 — Bộ triage thật (phần chính)

**Claude dựng** (`lab2_triage/`):

- `alerts.py`: khoảng 30 cảnh báo giả, sinh tất định. Có ca vô hại quen thuộc, ca có nguyên nhân tìm được, ca **trông như vô hại nhưng không phải**, và ca **không đủ bằng chứng** để kết luận.
- `fake_ops.py`: các tool chỉ đọc cho model điều tra, dự kiến gồm `get_logs`, `get_metrics`, `get_deploys`. Mỗi dòng bằng chứng có một mã riêng. Nhờ có tool, model thật sự phải chọn bước tiếp theo.
- `grade.py`: chấm theo đáp án có sẵn, **chỉ chạy sau khi xong cả lô**.
- `report.py`: tỉ lệ lọc / loop / fallback, số lần gọi model, token, tiền, lối ra, số ca đúng.

> **Checker khác bộ chấm điểm.** Checker chạy *trong* loop và không được biết đáp án, vì ngoài đời không ai có đáp án. Bộ chấm chạy *sau* và có đáp án, để đo xem checker tốt đến đâu. Để checker nhìn vào đáp án là làm hỏng cả lab.

**Bạn thiết kế.** Trả lời trong `PLAN.md` trước khi có dòng code nào của `triage.py`:

| Phần | Câu hỏi phải tự quyết |
|---|---|
| Bộ lọc | Luật nào đủ chắc để đóng cảnh báo mà không cần nhìn thêm? Bỏ sót một sự cố thật so với gọi model thừa một lần, cái nào đắt hơn? |
| Mục tiêu | "Đã chẩn đoán xong" viết thành phép kiểm đúng/sai như thế nào? |
| Checker | Ngoài việc có đủ trường, code kiểm được gì bằng máy? Gợi ý: mã bằng chứng, danh sách nguyên nhân, danh sách hành động cho phép. Lỗi nào nó vẫn không bắt được? |
| Phản hồi | Khi checker không cho qua, model có được biết lý do không? Lý do đó nằm ở đâu trong lịch sử (nhớ lại bốn chỗ của Module 1)? |
| Quay tại chỗ | Model thật hiếm khi viết lại y hệt từng chữ. So sánh cái gì để biết hai lần thử là một? |
| Ngân sách | Bao nhiêu lượt, bao nhiêu tiền cho *mỗi* cảnh báo? Kiểm tra trước hay sau khi gọi? Trần tiền có thật sự chạm tới được không? |
| Fallback | Trả về gì để người trực dùng được ngay? Có kèm những gì loop đã tìm thấy không? |

**Các bước**, mỗi bước là một run để biết từng phần đóng góp gì:

1. `m2-s1`: loop và fallback, checker tối thiểu như của bài, chưa có bộ lọc.
2. `m2-s2`: thay bằng checker của bạn.
3. `m2-s3`: thêm phản hồi từ checker và cách phát hiện quay tại chỗ của bạn.
4. `m2-s4`: thêm bộ lọc. Chạy 3 lần để thấy độ dao động.

**Tiêu chí đạt:**

| # | Tiêu chí | Đo bằng |
|---|---|---|
| 1 | 100% cảnh báo có kết quả cùng một dạng, có `via` và lối ra; không ca nào làm chương trình dừng | `report.py` |
| 2 | Mỗi lối ra có ít nhất một test chạm tới, dùng model giả của Lab 1 | test nhỏ, $0 |
| 3 | Bộ lọc không đóng nhầm sự cố thật nào | `grade.py` |
| 4 | Ca không đủ bằng chứng thì vào fallback, không bị đoán bừa | `grade.py` |
| 5 | Trong các ca checker cho qua, biết rõ bao nhiêu ca thật ra sai. Không đòi bằng 0, nhưng phải có con số và ví dụ | `grade.py` |

## Lab 3 — Ba thí nghiệm

| Thí nghiệm | Kiểm ý nào của bài | Cách làm | Ghi lại |
|---|---|---|---|
| **A. Ba cấu trúc** | Loop tốn khoảng 4 lần; lọc trước thì rẻ hơn | Cùng bộ cảnh báo, chạy bốn cách: chỉ code, một lời gọi model mỗi cảnh báo, chỉ loop, và cả ba lớp | Token, tiền, số ca đúng, số sự cố bỏ sót |
| **B. Ai chấm bài** | Model tự xem lại bài không phải là checker | Giữ nguyên loop, chỉ đổi người quyết định dừng: model tự nói "đã đúng" so với checker của bạn | Số ca được cho qua mà thật ra sai |
| **C. Nuôi bộ lọc** | "Grow the filter, not the loop" | Tìm chẩn đoán loop đưa ra từ hai lần trở lên, viết thành luật, rồi chạy trên **một lô cảnh báo mới** | Số lần gọi model giảm bao nhiêu, có đóng nhầm ca nào không |

Lưu ý khi đọc kết quả:

- **A:** con số 4 lần của Anthropic đo trên traffic của họ. Tỉ lệ của bạn có thể khác nhiều; hãy giải thích vì sao thay vì cố cho khớp. Cách "một lời gọi" phải được đưa sẵn bằng chứng, nếu không thì so sánh không công bằng.
- **B:** kết quả "không khác nhau" cũng là dữ liệu. Nghiên cứu của Huang nói về lập luận, còn đây là điều tra có tool.
- **C:** phải dùng lô mới. Luật viết từ lô cũ rồi thử lại trên chính lô đó thì chắc chắn trông đẹp.

## Cấu trúc file dự kiến

```
loop/src/
  README.md
  common.py              nối tới llm.py, bảng đơn giá, spent()
  lab1_skeleton/         hybrid.py · fakes.py · RESULT.md
  lab2_triage/           alerts.py · fake_ops.py · grade.py · report.py   (Claude)
                         PLAN.md · triage.py · RESULT.md                  (bạn)
  lab3_experiments/      PLAN.md · RESULT.md · script chạy
```

## Chi phí ước tính

Ước tính thô, chưa đo: khoảng 12 cảnh báo tới được loop × tối đa 3 lượt × khoảng 2.000 token ≈ **70.000 token input** cho một lần chạy đủ ba lớp. Một lần chạy không có bộ lọc (30 cảnh báo) khoảng 180.000. Để so sánh, một lần chạy Lab 1 của Module 1 trung bình là 291.000. Sau run đầu tiên, thay các số này bằng số thật.

## Cần bạn chốt

1. **Bài toán.** Đề xuất: alert triage, đúng bài gốc. Phương án khác là loop sửa code tới khi test qua: checker có sẵn và rất rõ, nhưng bộ lọc và fallback gần như không có việc để làm, và bài gốc để dạng đó cho phần *loop handbook*.
2. **Model.** Đề xuất: giữ `gemini-3.5-flash-lite` như Module 1 để so sánh được.
3. **Lab 1 làm tay hay bỏ qua.** Đề xuất: làm. Nó miễn phí, và các điểm yếu tìm thấy ở đó là đầu vào cho phần thiết kế của Lab 2.

Khoá học có sẵn skill `/agents-course:goal-test` và agent `loop-critic` cho phần checker. Nên tự viết checker một lần ở Lab 2 rồi mới dùng, để biết chúng đang làm hộ phần nào.
