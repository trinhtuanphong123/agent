# Bước 1: Phá gate của bài

**Câu hỏi:** gate của bài hứa "không chắc thì đẩy lên". Khi gặp thứ nó không biết, nó có thật sự thấy là mình không chắc không?

Chạy từ thư mục này, không gọi mạng, $0:

```
python pha.py                    # mọi ca phá
python pha.py --thu "nội dung"   # đưa một email của bạn qua hai gate
```

## Lựa chọn và lý do

- **Chạy nguyên văn `bai_goc/train_gate.py` và `gate.py`** bằng `runpy` trong một thư mục làm việc riêng (`du_lieu/pha/<ca>/`, không commit). Chỉ thay `labels.csv`. Phép đo cần chia lại dữ liệu thì `clone` pipeline lấy từ chính lần chạy đó, nên cấu hình vẫn là của bài.
- **Hai gate.** Với khoảng 200 nhãn, thử nhanh cho thấy gate gần như không bao giờ đạt 0,85. Chỉ phá gate đó thì ca nào cũng bị đẩy lên và trông như an toàn, trong khi nó chưa bị thử.
  - *Gate nhỏ*: 249 email B, ba nhãn, đúng cỡ bài khuyên.
  - *Gate lớn*: 4.800 email Enron của C. `spam` thành `file` (dọn đi không cần đọc), `ham` thành `judge` (phải có người đọc). Lỗi duy nhất cần lo là thư thật đi vào `file`.
- **Có đối chứng.** Chèn từ quen thì so với cùng câu không có từ đó. Dán chân thư quảng cáo thì so với dán một đoạn trung tính.
- **Đếm trên thư thật, không chỉ trên câu tự viết.** Câu tự viết là ca minh hoạ; con số lấy từ thư thật của phần chấm C và từ toàn bộ từ vựng.
- **`muon` của mọi câu tự viết là `escalate`**, vì đó là các thư lạ hoặc cần người xử lý.
- **Trùng lặp:** hai văn bản có cosine TF-IDF ≥ 0,8 là một cặp; các cặp nối nhau thành nhóm. So chia ngẫu nhiên với chia giữ nguyên nhóm, trên cùng các tin.
- Không thử đổi nguồn dữ liệu (học Enron, chấm SMS) vì đó là bước 3a. Không vá gì ở bước này.

## Dự đoán, viết trước khi chạy

1. Gate nhỏ đẩy lên gần hết, kể cả thư nó đoán đúng.
2. Chuỗi rỗng và câu toàn từ lạ: vector toàn số 0, xác suất chỉ còn hệ số chặn, nên bị đẩy lên ở cả hai gate.
3. Câu lạ có một từ quen: từ lạ bị bỏ, vector được chuẩn hoá về độ dài 1, nên từ còn lại chiếm toàn bộ. Gate lớn cho qua, và confidence không đổi dù có 5 hay 50 từ lạ đi kèm.
4. Chân thư quảng cáo kéo một phần đáng kể (đoán 10–30%) thư thật đang bị đẩy lên sang `file`; đoạn trung tính gần như không.
5. `labels.csv` ba dòng: lỗi ngay ở bước chia. Ô `text` trống: lỗi ngay. Nhãn gõ lệch (`File`): không lỗi gì, chỉ âm thầm mất đường nhanh.
6. Trùng lặp: chia ngẫu nhiên đẹp hơn vài điểm phần trăm. Nhãn xáo ngẫu nhiên rồi nhân đôi mỗi dòng vẫn cho điểm trên 60%.

## Bổ sung sau đợt chạy đầu (dự đoán vẫn viết trước khi chạy phần này)

- **Hệ số chặn.** Đợt đầu cho thấy câu toàn từ lạ nhận đúng một con số cố định (0,578 và 0,648). Nó bị đẩy lên vì con số đó tình cờ dưới 0,85, không phải vì gate thấy lạ. Thử đổi vai: nhãn được đi nhanh là "bình thường" (ham), như một hàng rào cho qua thứ vô hại, trên cả Enron lẫn SMS. Đoán: Enron không qua, SMS qua.
- **Nhãn gõ lệch trên gate lớn.** Thử trên gate nhỏ không nói lên gì vì nó vốn không cho gì đi nhanh. Đoán: thừa dấu cách làm mất hết đường nhanh mà điểm tự báo không đổi.
- **21 từ mạnh × 10 câu tiếng Việt**, để không chỉ dựa vào một từ. Đoán: trên một nửa số cặp qua.
