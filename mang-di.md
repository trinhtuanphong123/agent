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

## Gate

**Dấu hiệu:** model lớn đang làm nhiều việc chỉ là chọn một trong vài nhãn; hoặc đã có gate mà gần như không gì đi đường nhanh, ngưỡng là số chép sẵn (0,85), chưa ai thử đầu vào lạ.

**Cách làm:**
1. Cho classifier rẻ (TF-IDF + logistic regression) và model cùng trả lời khoảng 200 tin người đã gắn nhãn, so độ đúng của từng bên và của cả hệ ghép. (Lab: classifier thắng ở SMS, model thắng ở email; ghép lại gọi model khoảng 20% số tin và thường đúng hơn model một mình.)
2. Viết ra giá của một lần đẩy lên và của từng loại lỗi. Chấm mọi nhãn bằng cross-validation, lấy ngưỡng có tổng giá thấp nhất; tách ngưỡng theo nhãn khi giá các loại lỗi khác nhau. Chọn lại mỗi lần học lại. (Lab, 200 nhãn Enron: 0,85 không cho gì qua; chọn theo giá thì 82% đi nhanh, sai 1,3%.)
3. Đẩy lên khi: nhãn không có cách xử lý, dưới ngưỡng, hoặc gate nhận ra quá ít từ. Định sẵn đường đi khi model không trả lời. Không mang gate sang nguồn khác khi chưa có nhãn ở đó. (Lab: Enron sang SMS đúng 20%, điều kiện từ quen không chặn được.)
4. Học lại từ tin đã đẩy lên. Chỉ dùng câu trả lời của model làm nhãn khi lỗi của nó trên nhãn người ít và không dồn một phía. (Lab: SMS, lỗi 71 so với 1, học lại mất hết lợi ích. Nguyên nhân là lỗi dồn một phía: chưa kiểm riêng.)

**Kiểm hiệu quả:** giá phải thấp hơn cả "đẩy lên hết" lẫn "cho qua hết", trên tin chưa dùng để chọn ngưỡng, rút lại nhãn nhiều lần. Luôn báo tỉ lệ đi nhanh cạnh độ đúng. Gửi thử chuỗi rỗng, ngôn ngữ khác, tin thật dán thêm đoạn quảng cáo. Mỗi tuần người xem lại vài chục tin đường nhanh, vì tỉ lệ sai gate tự ước không thấy sự cố (lab: tự báo 0,3%, thật 7,4%).

**Không dùng:** một lần sai đắt tới mức cần đúng trên 99% mà chỉ có vài trăm nhãn; người gửi có lý do đánh lừa gate; nhãn cần cân nhắc nhiều (lab: ba nhãn công việc, 249 email, chỉ rẻ hơn 5%).
