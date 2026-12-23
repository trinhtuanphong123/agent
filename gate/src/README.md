# Module 3 — Gate: thực hành

**Trạng thái:** xong trang lý thuyết `noi-dung/index.html` (gộp *Cheap Decisions* và *Gates in Practice*). Chưa có lab. **Việc kế tiếp:** nhận bài gốc *Gate practice*, đọc `huong-dan-lab.md`, rồi lập kế hoạch lab ở phiên mới.

## Các ý cần kiểm

Cột "Tra nguồn" là đối chiếu tài liệu ngày 24/12/2026. Chưa ý nào được đo trong repo này.

| # | Ý trong bài | Tra nguồn | Đo trong lab |
|---|---|---|---|
| 1 | Confidence 0,9 không có nghĩa là đúng 90% | Đúng trên jev-phishing-bench: nói 92,1%, đúng 60,6% (n = 287, Jev 1.13). Có bộ dữ liệu khác thì khớp | |
| 2 | Confidence ít nhất cũng là thứ hạng | Không phải lúc nào cũng vậy: cùng bộ trên, từ 0,70 tới 0,95 độ đúng không tăng | |
| 3 | Đẩy khoảng giữa lên thì phần còn lại không sai | Đúng trên SMS (827 tin, 0 lỗi); trên Enron lọt 7 lỗi | |
| 4 | Ngưỡng là quyết định về giá | Suy ra từ phép tính hoà vốn | |
| 5 | Tách câu gộp thành nhiều câu hẹp thì chính xác hơn | Đúng trên jev-phishing-bench, cần 1.000 nhãn để cộng lại | |
| 6 | Logistic regression không thua thứ gì | Chỉ đúng khi dữ liệu mới giống dữ liệu cũ | |
| 7 | Một temperature với 50 nhãn là đỡ | Không xác minh được cho Jev | |

Trong `.env` hiện chưa có nhà cung cấp Jev. Muốn đo Jev thì phải hỏi người học trước.
