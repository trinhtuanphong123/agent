# Bước 2: Xây một gate dùng được

**Câu hỏi lớn:** 200 nhãn có cho ra một gate dùng được không, và ngưỡng 0,85 của bài có làm đúng việc của nó không?

```
python diem.py               # học và lưu điểm của mọi lần lấy mẫu vào du_lieu/xay/ (chậm nhất)
python xay.py                # so các bản gate trên lô sửa
python xay.py --lo cham      # chỉ chạy một lần, sau khi đã chốt mọi bản
```

## Lựa chọn và lý do

- **Bài toán:** hai bộ C (SMS, Enron). Cả hai nhãn đều có đường nhanh: `spam` vào thùng rác, `thường` vào hộp thư. Có vậy mới so được một ngưỡng chung với mỗi nhãn một ngưỡng (ý 4).
- **Chia dữ liệu:** lô chấm 1.000 tin, là đúng các tin Jev đã chấm, để so theo cặp và để bước 3a dùng lại. Lô sửa 1.000 tin. Phần còn lại là kho để rút nhãn. Tin trong kho gần giống (cosine ≥ 0,8) một tin ở hai lô kia thì bỏ.
- **Cỡ nhãn:** 200, 500, 1.000, 3.000. Kế hoạch ghi 4.000, nhưng sau khi tách hai lô thì kho không đủ. `n` là tổng số nhãn; như bài, 75% để học và 25% để riêng.
- **Lặp:** rút lại nhãn nhiều lần (200 lần ở cỡ nhỏ, 24 lần ở 3.000). Ở 3.000, các lần rút dùng chung phần lớn kho nên độ dao động bị đo thấp hơn thật.
- **Học một lần, so nhiều bản:** các bản gate chỉ khác cách quyết định trên cùng xác suất đã lưu, nên so sánh là theo cặp.
- **Giá giả định:** đẩy lên 1, model lớn luôn đúng. Giá chung: mỗi lần sai 20 (hoà vốn ở 5% sai). Giá lệch: vứt nhầm thư thường 100, để lọt spam 5. Đẩy lên hết tốn 1.000 cho 1.000 tin, là mốc phải thắng.
- **Đếm lỗi:** tỉ lệ sai trên đường nhanh kèm số ca và cận trên 95% (Clopper-Pearson) của một lần chạy, không gộp các lần như thể độc lập vì chúng chấm cùng 1.000 tin.
- **Kiểm lại lỗi của bước 1:** mỗi bản đều thử chuỗi rỗng và 10 câu tiếng Việt.

## Dự đoán, viết trước khi chạy

1. 200 nhãn, ngưỡng 0,85: trên 80% số lần không cho gì qua ở Enron. SMS thì tin thường qua được một ít.
2. Từ 200 lên 3.000 nhãn: độ đúng tăng ít (vài điểm) nhưng tỉ lệ đi nhanh tăng rất nhiều.
3. Classifier nói non: ở dải 0,6–0,7 nó đúng trên 85%. Thứ hạng thì giữ được: dải cao hơn đúng hơn.
4. 0,7 rẻ hơn 0,85, và 0,95 thì gần như không cho gì qua, ở mọi cỡ trừ 3.000.

## Ba lần sửa (viết sau khi xem bản đầu trên lô sửa, trước khi chạy từng bản)

Lỗi thấy ở bản đầu: Enron 200 nhãn, 200/200 lần không cho gì qua ở 0,85, trong khi dải nói 0,64 đúng 99,4%. Classifier nói non nên 0,85 là mức nó hiếm khi chạm tới.

1. **Temperature học từ 50 nhãn để riêng, giữ ngưỡng 0,85.** Nhắm vào lỗi nói non; kiểm luôn ý "50 nhãn là đủ". Với hai nhãn, chỉnh temperature tương đương dời một ngưỡng chung, vì thứ tự không đổi. Đoán: đường nhanh mở trên 50%, nhưng dao động mạnh giữa các lần rút. Khi 50 nhãn tình cờ không có lỗi nào thì temperature tụt về 0 và gate cho qua tất cả.
2. **Chọn ngưỡng theo giá, trên điểm cross-validation của cả n nhãn, mỗi nhãn một ngưỡng.** Lý do: 50 nhãn quá ít để chọn điểm cắt; mọi nhãn đều dùng được cho cả học lẫn chọn. Chạy kèm hai đối chứng: cùng cách chọn trên 50 nhãn, và một ngưỡng chung. Đoán: rẻ hơn bản 1 và ít dao động hơn; tách ngưỡng có lợi rõ ở giá lệch, gần như không ở giá chung.
3. **Đẩy lên khi gate nhận ra quá ít từ.** Bản 2 hạ ngưỡng nên câu lạ của bước 1 sẽ lọt. Sàn: mức 5% thấp nhất của tỉ lệ từ quen trên 25% nhãn để riêng. Đoán: chặn gần hết câu Việt có dấu, mất dưới 5 điểm đường nhanh.

## Chốt trước khi mở lô chấm

Kết quả lô sửa: bản 1 mở đường nhanh nhưng dao động mạnh; bản 2 rẻ và đều hơn; bản 3 chặn câu lạ với giá 2–5 điểm đường nhanh. Không chỉnh thêm gì sau điểm này. Bản cuối là bản 3, giá chung.

Thêm vào lần chấm:
- Mốc "cho qua hết" (không ngưỡng). Đoán: ở 200 nhãn đắt ngang đẩy lên hết.
- ECE trước và sau temperature. Đoán: giảm hơn một nửa ở trung vị, nhưng có vài phần trăm số lần tệ đi.
- Tỉ lệ sai và cận trên mà người dùng tự tính được từ nhãn của mình, so với lô chấm. Đoán: tự tính lạc quan hơn thật, và cận trên ở 200 nhãn cỡ 3–4%.
- Chân thư quảng cáo của Lab 1 trên bản cuối (`phu.py`). Đoán: tệ hơn Lab 1 vì ngưỡng thấp hơn, trên 20% thư thật.
- 249 email B, ba nhãn, `judge` luôn đẩy lên (`phu.py`). Đoán: đi nhanh khoảng 30%, sai khoảng 8%, tức gần như không lợi ở giá 20.
