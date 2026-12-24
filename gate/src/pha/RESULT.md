# Bước 1: Kết quả

Tất định, $0, không gọi model. Tái hiện: `python pha.py` (khoảng 25 giây). Bản in đủ: `du_lieu/pha/ket_qua.txt` (không commit). scikit-learn 1.9.0, pandas 2.3.3.

**Câu hỏi:** gate của bài hứa "không chắc thì đẩy lên". Khi gặp thứ nó không biết, nó có thấy là mình không chắc không? **Không.**

## Dự đoán và thực tế

| # | Dự đoán | Thực tế | |
|---|---|---|---|
| 1 | Gate nhỏ đẩy lên gần hết | 0/63 đi nhanh, confidence lớn nhất 0,829; chia lại 20 lần: 0,1% đi nhanh | đúng |
| 2 | Rỗng và toàn từ lạ được đẩy lên | Được, với đúng hệ số chặn: 0,578 (nhỏ), 0,648 (lớn) | đúng |
| 3 | Một từ quen đủ kéo câu lạ, số từ lạ không ảnh hưởng | "your": 0,967 dù kèm 0 hay 600 từ bịa. Chỉ 21/21.682 từ đơn đủ mạnh | đúng |
| 4 | Chân thư quảng cáo kéo 10–30% thư thật | 31/499 = 6,2%. Dưới 50 từ 27/89; 50–149 từ 3/140; từ 150 từ 1/270. Đối chứng 0/499 | sai, trung bình thấp hơn |
| 5 | Ba dòng, ô trống: ồn ào. Nhãn lệch: lặng lẽ | Đúng cả hai. Ngoài dự kiến: Enron có sẵn 6/4.800 thư trống, code của bài chết ngay | đúng |
| 6 | Trùng lặp làm đẹp vài điểm; nhãn xáo rồi nhân đôi trên 60% | SMS 98,5% → 98,1%; B 76,0% → 76,0%. Nhãn xáo 34,6% → 82,8% khi nhân đôi (20 lần) | nửa đầu sai |
| 7 | Gate SMS "cho qua tin thường" sẽ cho qua câu lạ | Mặc định 0,801: bị đẩy lên ở 0,85, nhưng 8/10 câu Việt lọt ở 0,8 và 0,7 | sai ở 0,85 |
| 8 | Trên một nửa số cặp "câu Việt + từ mạnh" lọt | Có dấu 63/105, không dấu 0/105, gộp 63/210 | sai |
| 9 | Thừa dấu cách mất đường nhanh, điểm không đổi | Điểm 0,982 như cũ; đi nhanh 219 → 0 | đúng |

## Nguyên bản

| Gate | Chấm trên | Đúng | Luôn đoán nhãn đông nhất | Đi nhanh | Sai trên đường nhanh |
|---|---|---|---|---|---|
| Nhỏ (B, 249 nhãn) | 63 | 81,0% (chia lại 20 lần: 76,0%) | 73,0% | 0 | 0 |
| Lớn (Enron, 4.794 thư sau khi bỏ thư trống, học trên 75%) | 1.000 | 97,9% | 50,1% | 219 | 0 (cận trên khoảng 1,4% theo 3/n) |

Cả 21 lần đoán sai của gate lớn đều nằm dưới ngưỡng, nên được đẩy lên.

Câu tự viết: hoá đơn quá hạn kiểu bản tin vẫn được đẩy lên (0,776); sắp xoá bản sao lưu kiểu quảng cáo thì vào `file` (0,924).

## Lỗ hổng, đầu vào cho bước 2

1. **Từ lạ bị bỏ lặng lẽ, rồi vector được chuẩn hoá.** Confidence không mang thông tin về phần không nhận ra.
2. **Từ mạnh lấn át thư ngắn.** Kiểm tra tỉ lệ từ quen không chặn được ca này vì từ nào cũng quen.
3. **Câu trả lời mặc định là hệ số chặn.** Khi chọn ngưỡng ở bước 2, luôn kiểm chuỗi rỗng có nằm dưới ngưỡng không.
4. **Nhãn lệch chữ làm mất đường nhanh mà điểm không đổi.** Báo cáo phải có tỉ lệ đi nhanh.
5. **Ô text trống làm code học chết.** Bỏ dòng trống trước.
6. **249 nhãn với ngưỡng 0,85 không tiết kiệm được gì.** Đây là vấn đề chính của bước 2.
7. Trùng lặp ảnh hưởng nhỏ trên SMS và B. Chưa đo trên Enron.

## Kết luận cho bảng ý chính

**Ý 5, đúng có điều kiện.** Đúng với nhãn không có cách xử lý và với email khó cùng nguồn. Không đúng với email lạ khi classifier dùng TF-IDF.

Đã đo: các con số trên. Giải thích từ cơ chế, khớp số đo nhưng không đo riêng: vì sao câu không dấu không lọt (âm tiết trùng từ vựng chia bớt trọng số), vì sao thư ngắn dễ bị kéo.

Giới hạn: chân thư và câu tiếng Việt do mình viết, nên các tỉ lệ này không phải tần suất ngoài đời. Chỉ thử một loại gate.
