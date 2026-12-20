# Module 0 — Introduction: thực hành

## Vì sao chưa có code

Module 0 là tấm bản đồ: nó nói agent là gì, năm lớp là gì, và khi nào không nên dùng agent. Chỗ hợp lý nhất để bắt đầu viết code là Module 1 (context) và Module 2 (loop vs workflow), vì ở đó khoá học đưa ra các mặc định và bản build cụ thể. Nếu tự viết một agent loop ngay bây giờ, bạn sẽ làm lại phần của Module 2, mà lại chưa có kiến thức về context và harness để làm cho đúng.

Phần thực hành của Module 0 vì thế là **bài tập trên giấy**: dùng các khái niệm vừa học để phân tích hệ thống thật và chọn một dự án mang theo suốt khoá.

## Bài tập (khoảng 30 phút)

Ghi câu trả lời vào file `bai-tap.md` ngay trong thư mục này.

### 1. Phân loại 5 hệ thống bạn biết

Chọn 5 sản phẩm AI bạn từng dùng hoặc từng làm, ví dụ: một chatbot hỏi đáp, gợi ý code tự động trong editor, một coding agent chạy trong terminal, bot chăm sóc khách hàng của ngân hàng, một pipeline tóm tắt email. Với mỗi hệ thống, trả lời:

- Nó là **chatbot**, **workflow** hay **agent**? Căn cứ vào câu hỏi: *ai quyết định bước tiếp theo?*
- Nó ở **cấp độ** nào (0–4)?

### 2. Chọn dự án để mang theo cả khoá

Khoá học nói: học theo thứ tự, và luôn có một thứ để build. Hãy mô tả dự án bạn muốn làm trong 3–5 câu, rồi trả lời hai vế của dấu hiệu nhận biết:

- (1) Bạn có **liệt kê được các bước** từ trước không?
- (2) Bạn có **kiểm tra được kết quả** sau đó không?

Từ đó đặt dự án lên bậc thang: 1 lời gọi model → workflow → 1 agent → nhiều agent. Chọn bậc thấp nhất mà vẫn làm được việc.

### 3. Phác năm lớp cho dự án đó

Viết đúng một dòng cho mỗi lớp:

| Lớp | Câu hỏi | Dự án của bạn |
|---|---|---|
| Context | Nó thấy gì? | |
| Loop | Ai quyết định bước tiếp? | |
| Gate | Ai phân loại việc đến? | |
| Harness | Nó với tới được đâu? | |
| Evals | Sao biết nó chạy đúng? | |

Ô nào bạn chưa điền được thì cứ để trống. Đó chính là module bạn cần đọc kỹ nhất.

## Khi nào quay lại file này

- **Module 1–2:** đối chiếu lại câu trả lời bài 2. Dự án của bạn có thật sự cần agent không, hay một workflow là đủ?
- **Module 5:** dùng dòng Evals ở bài 3 làm điểm xuất phát cho bộ test đầu tiên.
