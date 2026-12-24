# Bước 2: Kết quả

$0, không gọi model. `diem.py` khoảng 6 phút, `xay.py` và `phu.py` dưới 1 phút. Bản in đủ trong `du_lieu/xay/` (`sua.txt`, `cham.txt`, `phu.txt`, không commit). Lô chấm: Enron 1.000, SMS 971 (29 tin Jev không khớp duy nhất với bộ gốc). Lô chấm Enron đã được dùng ở bước 1 để đếm vài số tổng, không dùng để chỉnh gì.

**Câu hỏi:** 200 nhãn có cho ra gate dùng được không, và 0,85 có làm đúng việc không? **Có với hai bộ spam, và không.**

## Kết quả trên lô chấm, 200 nhãn, trung vị (khoảng 90% số lần rút)

Đẩy lên 1, sai 20; đẩy lên hết = 1.000. "Lệch": vứt nhầm 100, lọt spam 5, ngưỡng chọn theo đúng giá đó.

| Bản | Enron đi nhanh | sai/đường nhanh | giá | SMS đi nhanh | sai/đường nhanh | giá |
|---|---|---|---|---|---|---|
| Cho qua hết | 100% | 5,84% | 1.160 (759–1.740) | 100% | 4,83% | 947 (659–1.381) |
| 0. Bài, 0,85 | 0% (0–0) | không có | 1.000 | 0% (0–3) | 0,06% | 996 |
| Cố định 0,7 | 9% | 0,00% | 913 | 67% | 0,85% | 447 |
| 1. Temperature, 50 nhãn | 86% (75–92) | 2,31% | 487 (341–989) | 89% (81–97) | 2,70% | 540 (321–995) |
| 2 đối chứng: theo giá, 50 nhãn | 83% | 2,27% | 495 (349–1.052) | 84% | 2,26% | 515 (341–957) |
| 2 đối chứng: một ngưỡng | 82% | 1,29% | 384 (295–573) | 81% | 1,14% | 380 (256–531) |
| 2. Theo giá, CV, hai ngưỡng | 82% (69–92) | 1,32% | 370 (290–606) | 83% (65–92) | 1,34% | 390 (270–568) |
| 3. Thêm sàn từ quen | 78% (65–88) | 1,25% | 393 (313–616) | 80% (62–88) | 1,21% | 399 (280–564) |

Bản 3 theo số nhãn (200, 500, 1.000, 3.000): Enron 393, 296, 252, 209; SMS 399, 239, 188, 171.
Giá lệch, 200 nhãn, một ngưỡng so với hai: Enron 691 và 556; SMS 349 và 305. Bản 3 giá lệch Enron: 582 (416–1.290).

Lưu ý khi so 1 với 2: bản 2 vừa chọn ngưỡng trên nhiều nhãn hơn, vừa học trên cả 200 nhãn thay vì 150. Chưa tách hai phần này.

## Dự đoán và thực tế

| Dự đoán | Thực tế | |
|---|---|---|
| Trên 80% số lần không cho gì qua ở Enron | 100% | đúng |
| Thêm nhãn: độ đúng tăng ít, đi nhanh ở 0,85 tăng nhiều | 93,5 → 97,2%; 0 → 31% | đúng |
| Dải 0,6–0,7 đúng trên 85%, thứ hạng giữ | Enron 99,6%, SMS 92,7%; thứ hạng giữ | đúng |
| 0,7 rẻ hơn 0,85 | đúng ở mọi cỡ khi giá chung | đúng |
| Temperature làm vài phần trăm số lần tệ đi | 0%; ECE 32,7 → 2,6 (Enron), 22,4 → 2,7 (SMS) | sai |
| Bản 2 rẻ và đều hơn bản 1 | đúng, nhưng nhờ dùng hết nhãn, không nhờ cách tính giá | đúng một nửa |
| Tách ngưỡng chỉ lợi ở giá lệch | đúng | đúng |
| Sàn chặn câu Việt có dấu, mất dưới 5 điểm | còn 0–2%; mất 3–4 điểm | đúng |
| Cho qua hết đắt ngang đẩy lên hết | 1.160 và 947 | đúng |
| Tự tính lạc quan, cận trên 3–4% | tự tính 0,0% so với 1,1% (Enron); cận trên 2,5–2,8% | gần đúng |
| Chân thư quảng cáo trên 20% | 27% (3–46), thư dưới 50 từ 80%; 1.000 nhãn: 24% và 77%; đối chứng 0%. 20 lần rút | đúng |
| B: 30% đi nhanh, sai 8%, gần như không lợi | 33,8%, sai 4,3%, giá 951 (791–1.145), 20 lần | gần đúng |

## Đọc kết quả

- Thật vượt cận trên tự tính: 8% (200 nhãn), 21% (Enron 1.000), 17% (Enron 3.000). Chọn ngưỡng và ước lượng trên cùng nhãn nên cận không còn đúng 95%.
- Jev trên cùng lô chấm: dải từ 0,95 có 698 email Enron, đúng 99,6%; 707 tin SMS, đúng 100%. Dùng cho bước 3a.
- Giả thuyết, chưa đo riêng: nói non do phần phạt L2 của logistic regression khi ít nhãn.

## Giới hạn

Hai bộ spam đều dễ. Giá là giả định, model lớn coi là luôn đúng. Ở 3.000 nhãn các lần rút trùng nhau phần lớn nên khoảng dao động bị hẹp giả. Chưa có cách nào chống được chân thư quảng cáo.
