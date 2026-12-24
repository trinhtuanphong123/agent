# Mang đi

Mỗi mục là một việc đã thử trong lab, viết để đưa riêng cho AI ở dự án khác làm theo. Số đo kèm theo chỉ nói về lab đó.

## Loop

**Dấu hiệu:** checker hầu như không từ chối; model chưa bao giờ nói "không biết"; có bước hỏi model "kết quả ổn chưa?"; agent lần nào cũng đọc gần như cùng một bộ nguồn; chưa ai thấy fallback chạy.

**Cách làm:**
1. Nếu mọi bằng chứng vừa một prompt, gom sẵn bằng code và gọi model một lần. Chỉ dùng loop khi bước sau phụ thuộc vào điều bước trước tìm ra, hoặc bằng chứng quá lớn. (Lab: kết quả tương đương, token còn 27%. Điểm loop bắt đầu có lợi: chưa kiểm.)
2. Checker viết bằng code, đòi chứng cứ theo từng loại kết luận, đòi nhiều nhất ở loại khiến không ai xem lại nữa ("vô hại", "xong"). Kiểm đủ trường hay trích dẫn có thật là chưa đủ. (Lab: bài sai được cho qua giảm từ 23/48 xuống 1/23.)
3. Mọi lối ra về fallback: "không biết", lặp (so với mọi lượt trước), hết lượt, hết tiền (cộng giá thật), exception. Fallback luôn ghi lý do; exception phải báo to vì nó che cả lỗi code.
4. Bộ lọc chỉ đóng khi khớp trọn một mẫu đã biết là tốt, không đóng theo nguồn gửi.

**Kiểm hiệu quả:** thay model bằng hàm trả lời theo kịch bản (sai mà đủ định dạng, A-B-A-B, ném lỗi, trả rỗng) để thử từng lối ra. Cho checker mới chấm lại bài đã nộp, đếm cả bài sai bị chặn lẫn bài đúng bị từ chối oan. Kết luận trên ca chưa từng nhìn khi sửa.

**Không dùng:** đã có test hay compiler chấm trực tiếp đúng sai thì dùng chúng, đừng chế luật chứng cứ. Gọi nhầm người đắt hơn để lọt lỗi thì checker khó tính có thể lỗ (lab: 10/48 lượt gọi thừa).
