# Repo học agent engineering

Vừa học vừa làm lab theo một khoá về agent. Người học cần ba thứ: hiểu lý thuyết, thấy bằng số đo là lý thuyết đó đúng hay sai, và mang được sang dự án khác. Trả lời và viết nội dung bằng tiếng Việt, giữ thuật ngữ tiếng Anh.

## Cấu trúc

Mỗi module (`introduction/`, `context/`, `loop/`, ...) gồm:

- `noi-dung/index.html`: trang bài học. `lab/` là bài viết về lab, `doc-them/` là bài đọc ngoài khoá.
- `src/README.md`: kế hoạch lab và trạng thái. Đọc file này trước khi làm lab của module.
- `src/<lab>/`: code, kèm `PLAN.md` (thiết kế) và `RESULT.md` (dự đoán, số đo, kết luận).

## Trang HTML

Trước khi viết hay sửa trang, đọc cả hai file ở gốc repo:

- `huong-dan-viet.md`: phân biệt bài lý thuyết và bài lab, cách dẫn dắt, giọng văn, quy trình và bước kiểm tra.
- `template-giao-dien.html`: CSS, bố cục, cách trình bày hình, biểu đồ, ảnh, bảng, code. Copy file này để làm trang mới.

`index.html` ở gốc repo gộp mọi trang để đọc liền, do `python ghep_trang.py` sinh ra. Sửa trang trong module rồi chạy lại script, không sửa thẳng `index.html`; trang mới thì thêm vào danh sách `MODULE` trong script.

`harness/noi-dung/index.html` là bài lý thuyết mẫu. Khi quy ước thay đổi, sửa ở hai file đó, không chép luật sang đây.

## Kiểm chứng kiến thức

Coi điều bài gốc nói là nhận định cần kiểm, không phải sự thật có sẵn.

- Với mỗi ý chính đo được, làm thí nghiệm nhỏ có đối chứng, chỉ đổi một yếu tố. Ý không đo được ở đây thì đối chiếu tài liệu chính thức hoặc paper.
- Nói rõ mỗi ý thuộc loại nào: đã đo và đúng, chỉ đúng trong điều kiện nào, đo ra khác, hay chưa kiểm. Kèm model, số lần chạy và số đo. Tách số đo khỏi giả thuyết.
- Khi kết quả khác bài gốc, giữ ý của bài gốc, thêm một hai câu ngay tại chỗ đó và link sang bài lab, không âm thầm sửa. Ví dụ: bài nói đặt giá trị động ở cuối để giữ cache; đo trên Gemini thì đặt cuối system prompt vẫn trượt 5/5, phải đặt sau một tin nhắn đầu cố định mới trúng 3/3.

## Lab

Trước khi lập kế hoạch hay làm lab, đọc `huong-dan-lab.md` ở gốc repo: chọn thực hành cái gì, bốn bước Phá, Xây, Đo, Mang đi, thế nào là đủ, và cách đo cho đáng tin.

- Trừ việc chọn model (xem mục dưới), Claude tự quyết thiết kế, viết code, chạy và kết luận. Ghi lựa chọn và lý do vào `PLAN.md`. Chỉ hỏi khi câu trả lời làm đổi hẳn mục tiêu của lab.
- Người học tham gia khi muốn, không phải điều kiện để làm tiếp.
- `lab1_bad_agent/agent.py` cố tình sai để làm mốc so sánh, nên giữ nguyên.
- Module sau import lại `context/src/llm.py` và `context/src/tools/`, không copy.

## Model dùng cho lab

Người học quyết định model. Hạn mức gói Claude để dành cho việc trò chuyện, không dùng làm thí nghiệm.

- Mọi lời gọi model trong lab đi qua `context/src/llm.py`, dùng đúng nhà cung cấp và model trong `.env`. Không tự đổi model hay sửa `.env`. Nếu thấy cần model khác thì đề xuất và chờ đồng ý.
- Không dùng Claude Code làm model thí nghiệm hay để chấm điểm hàng loạt: không subagent, không `claude -p`, không tự đóng vai agent được đo.
- Khi lỗi key hoặc hết quota thì dừng và báo, không chuyển sang model khác.
- Script tự chạy và tự chấm, ghi chi tiết ra file, chỉ in bảng tóm tắt. Không đọc cả log hay `runs/` vào cuộc trò chuyện; chỉ mở phần cần để chẩn đoán.

## Chạy code

- Chạy từ `context/src` bằng `python` của máy (chỉ dùng thư viện chuẩn). `.venv` có cấu trúc kiểu Linux, không dùng được trong PowerShell.
- Thử miễn phí, không gọi mạng: `python lab1_bad_agent/agent.py --mock`. Lab 3 và 4 dùng `LLM_PROVIDER=mock`.
- Chạy mock trước để bắt lỗi code. Sau đó cứ tự chạy thật; chỉ hỏi trước khi cả đợt chạy dự kiến tốn hơn `MAX_RUN_COST_USD`.
- Key nằm trong `.env` ở gốc repo. Không đọc hay in file này; cần biết tên biến thì xem `.env.example`.
- Request và response của mỗi lần chạy nằm trong `runs/` (không commit). Đây là bằng chứng cho `RESULT.md`, đừng xoá.
- Claude tự chạy lệnh trong phạm vi repo. Không chạy lệnh tác động tới cả máy: cài hay gỡ phần mềm toàn cục, sửa registry, PATH, biến môi trường hệ thống, service, firewall, quyền admin, tắt tiến trình không do mình mở, xoá hay sửa file ngoài repo (trừ thư mục tạm và memory của Claude). Nếu thật sự cần thì giải thích và để người học tự chạy.

## Phiên làm việc

Mỗi lab hoặc mỗi phần một phiên. Khi xong, cập nhật trạng thái và việc kế tiếp trong `src/README.md` của module để phiên sau đọc là làm tiếp được, rồi nhắc người học mở phiên mới.
