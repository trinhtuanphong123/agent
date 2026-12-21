# Lab 2 — Kế hoạch: sửa agent theo bốn chỗ

Lab 1 là **chẩn đoán**: đo và chỉ ra bốn chỗ đặt sai context. Lab 2 là **điều trị có đối chứng**: sửa từng lỗi một, và sau mỗi lần sửa thì đo lại để biết chính xác lần sửa đó mang lại gì.

Nếu sửa cả bốn lỗi rồi chạy một lần, bạn sẽ thấy tổng token giảm nhưng không biết giảm nhờ đâu. Bạn cũng không kiểm được hai giả thuyết còn bỏ ngỏ ở bước 6 của audit: vì sao agent bỏ sót trang `docs/limits`.

## Mục tiêu

1. Đạt 5 tiêu chí trong README (prefix giữ nguyên, tool result gọn, tổng token giảm, đúng 9/9, cache nếu nhà cung cấp có báo).
2. Biết **mỗi** lần sửa đóng góp bao nhiêu, ghi vào `RESULT.md`.
3. Phân xử giả thuyết ở bước 6: H1 là mục tiêu bị chôn, H2 là bị câu gây nhiễu đánh lừa.

## Quy tắc chung

- Code nằm ở `lab2_good_agent/agent.py`. Copy từ Lab 1 rồi sửa dần. **Giữ nguyên** `TASK`, `fake_web.py`, model và nhà cung cấp, để so sánh công bằng.
- Mỗi bước là một lần chạy, đặt tên run theo bước: `Run("lab2-s1")`, `Run("lab2-s2")`, … Các bước **cộng dồn**: bước sau giữ mọi thay đổi của bước trước.
- Sau mỗi lần chạy, chạy cùng một bộ đo:
  ```
  python tools/prefix_check.py
  python tools/usage_report.py
  python tools/show_turn.py --turn <lượt cuối>
  ```
  Rồi ghi một dòng vào bảng trong `RESULT.md`.
- **Đoán trước, đo sau.** Trước mỗi lần chạy, ghi dự đoán vào `RESULT.md`. Học từ chỗ dự đoán sai nhiều hơn từ chỗ đúng.
- Chi phí: mỗi lần chạy Lab 1 trên Gemini Flash Lite khoảng $0.07, và các bước sau rẻ dần. Cả lab dưới $0.5.

## Bước 0 — Đo độ dao động của mốc so sánh

Model không tất định: chạy lại cùng một agent có thể ra số lượt khác, đọc trang khác, trả lời khác. Hiện bạn chỉ có **một** run Lab 1, nên chưa biết việc bỏ sót 2 trang `docs/limits` là lỗi lặp lại hay chỉ là xui.

- Chạy `python lab1_bad_agent/agent.py` thêm 2 lần.
- Ghi lại cho cả 3 run: số lượt, tổng prompt, những trang đã fetch, số dữ kiện đúng trên 9.

Câu hỏi cần trả lời: lỗi bỏ sót trang lặp lại ở mấy trên 3 run? Nếu chỉ 1 trên 3, việc phân xử H1 với H2 ở bước 3 sẽ cần nhiều run hơn.

## Bước 1 — System prompt ổn định (chỗ thứ nhất: system)

Sửa:
- `build_system_prompt()` chỉ còn những gì đúng ở **mọi** lần gọi, mọi người dùng.
- Đưa tên người dùng và ngày hiện tại xuống phần messages.

Câu hỏi thiết kế bạn phải tự quyết:
- **Agent có cần biết ngày không?** Gợi ý: đọc lại câu trong changelog của Kestrel về ngày giá mới có hiệu lực. Nếu cần, thì cần chính xác tới mức nào: giây, ngày hay tháng? Đặt nó vào tin nhắn nào?
- Ngày nên tạo một lần lúc bắt đầu run, hay tạo ở mỗi lượt? Mỗi cách ảnh hưởng prefix thế nào?

Đo — đạt khi `prefix_check.py` cho cột `system` là `=` ở **mọi** cặp lượt.

Dự đoán trước: khi system đã ổn định, cặp `10->11` sẽ trông thế nào? "Dùng lại" ở cặp đó còn bao nhiêu phần trăm?

## Bước 2 — Danh sách tool cố định (chỗ thứ hai: tools)

Sửa:
- Bỏ `tools_for_turn()`, gửi cùng một danh sách tool ở mọi lượt.
- Nếu vẫn muốn giới hạn việc gọi `search` sau một lúc, thì **chặn** trong `run_tool()` và trả về một câu từ chối, chứ không bỏ tool khỏi danh sách.

Câu hỏi thiết kế: có thật sự cần chặn `search` không? Lý do ban đầu để bỏ nó ("cho request gọn hơn") có còn đứng được không, khi đã biết định nghĩa tool chỉ chiếm khoảng 60 token?

Đo — đạt **tiêu chí 1**: mọi cặp có tools `=`, system `=`, msgs giữ `k/k`, dùng lại `100.0%`.

## Bước 3 — Nhắc mục tiêu ở đuôi (chỗ thứ tư: tail)

Làm bước này **trước** fetch-to-disk là có chủ ý. Bước này chỉ chạm vào H1, chưa chạm vào H2, nên tách được hai giả thuyết.

Sửa:
- Cứ 3–5 lượt, nối một tin nhắn nhắc mục tiêu vào sau kết quả tool.
- Không bao giờ sửa hay xoá các bản nhắc cũ.

Câu hỏi thiết kế:
- Nhắc nguyên `TASK`, hay một bản rút gọn? Có nên kèm danh sách những trang đã đọc / còn thiếu không? Danh sách đó do code tính (tất định) hay để model tự nhớ?
- Tin nhắn nhắc có role gì? Gợi ý: sau các message `tool`, thêm một message `user`.

Đo:
- Tiêu chí 1 vẫn phải đạt: bản nhắc chỉ được nối vào cuối, không được làm lệch phần đầu.
- Agent có fetch đủ 9 trang không? Đúng mấy trên 9?
- So với bước 0. Nếu giờ agent đọc đủ trang và trả lời đúng, đó là bằng chứng ủng hộ H1. Nếu vẫn bỏ sót, hoặc đọc đủ mà vẫn lấy nhầm số "Pro tier … million", thì nghiêng về H2.

## Bước 4 — Kết quả tool ra disk (chỗ thứ ba: disk)

Đây là bước tiết kiệm lớn nhất, theo kết luận Lab 1: `retrieved` chiếm 94.8% cửa sổ.

Sửa:
- `fetch` ghi cả trang ra file trong thư mục run (ví dụ `runs/<run>/pages/`), rồi chỉ trả về **đường dẫn và một dòng biên nhận** (theo mẫu `fetch_to_disk` trong trang bài học).
- Thêm tool để đọc từng phần file đó, ví dụ:
  - `grep(path, pattern)`: trả về các dòng khớp, có số dòng và giới hạn số dòng trả về;
  - `read_file(path, start, n)`: đọc một khoảng dòng, có giới hạn trên.

Câu hỏi thiết kế:
- Biên nhận ghi gì để model biết có nên đọc tiếp hay không? Kích thước, tiêu đề trang, danh sách heading?
- Giới hạn đầu ra của `grep` và `read_file` là bao nhiêu? Nếu bị cắt thì báo cho model thế nào?
- Biên nhận và kết quả tool có chứa gì thay đổi theo thời gian không (timestamp, đường dẫn tuyệt đối có ngày giờ)? Nếu có thì sao?
- An toàn: nếu model truyền `path` là `../../.env` thì sao? Giới hạn tool chỉ đọc trong thư mục `pages/`.

Lưu ý: tool mới phải có trong danh sách tool **từ lượt 1** (bước 2 vẫn áp dụng).

Đo — đạt **tiêu chí 2 và 3**: không message tool nào dài quá ~8.000 ký tự, và tổng prompt giảm rõ. Đúng mấy trên 9? `grep "vector limit"` sẽ trả về cả dòng của gói Free lẫn dòng của gói Pro. Model có phân biệt được không? Đây là phép thử thứ hai cho H2.

## Bước 5 — Chốt và audit lại

- Chạy bản cuối 2–3 lần (vì dao động, xem bước 0).
- Làm lại nhanh 7 bước audit trên một run của bản cuối.
- So sánh: `python tools/usage_report.py lab1-bad lab2-s1 lab2-s2 lab2-s3 lab2-s4`.
- Điền `RESULT.md`. Viết kết luận: mỗi chỗ trong bốn chỗ đóng góp bao nhiêu, và H1 hay H2 (hay cả hai) được ủng hộ.

## Những bẫy đã biết

- **Đừng xoá `thought_signature`** trong các message assistant: đó là lịch sử do model viết.
- **Đừng sửa lịch sử cũ**, kể cả để "dọn" bản nhắc cũ hay rút gọn kết quả tool cũ. Mọi thay đổi chỉ được nối vào cuối.
- **Kết quả tool phải tất định**: cùng input thì ra cùng output, không chèn giờ, không chèn số ngẫu nhiên.
- Mỗi lần chỉ sửa đúng thứ của bước đó. Nếu tiện tay sửa thêm, bạn sẽ không biết thay đổi nào gây ra kết quả nào.
