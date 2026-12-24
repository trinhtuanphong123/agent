# Bước 3: Kết quả

Model: `gemini-3.5-flash-lite`, temperature 0, một prompt không chỉnh. Khoảng 11.400 lời gọi, khoảng 3 triệu token vào, cỡ $0,9 theo đơn giá $0,30/$2,50 mỗi triệu token (tự tính, Gemini không trả cost). Câu trả lời: `context/src/runs/m3-do-*.jsonl`. Bảng in: `du_lieu/so_sanh.txt`, `hoc_lai.txt`, `hoc_lai_model.txt`.

## 3a. Cùng nguồn

| | Enron, 1.000 | SMS, 971 |
|---|---|---|
| Gemini | 97,9% (vứt nhầm 11, lọt 4, không trả lời 6) | 92,6% (vứt nhầm 71, lọt 1) |
| Jev, ngưỡng 0,5 | 95,6% (7, 37) | 98,2% (10, 7) |
| LR 200 | 94,2% (91,3–96,2) | 95,3% (93,1–96,7) |
| LR 500 | 95,9% | 97,5% |
| LR 1.000 | 96,5% (95,6–97,3) | 98,0% (97,4–98,5) |
| LR 3.000 | 97,3% (96,8–97,6) | 97,9% (97,7–98,2) |

- 6 email không trả lời đều là spam, `content_filter: PROHIBITED_CONTENT`. Tính là sai.
- Hỏi lại: khác nhãn 2/200 Enron, 6/200 SMS, 15/249 B.
- Đọc mẫu 24 trong 71 tin SMS vứt nhầm: phần lớn là tin bạn bè, tình cảm, tin rất ngắn; vài tin mập mờ thật (chuyển tiếp hàng loạt, quảng bá). Jev chấm trung vị 0,08.
- B (ba nhãn, model đọc quy ước): 80,7%, macro-F1 0,71; LR 76,0%, 0,64. Bắt được `judge` 83% so với 60%, `act` 61% so với 45%.

## 3a. Ghép gate bản cuối với model

| Nhãn | Enron: gọi model, cả hệ đúng, model đúng trên tin đẩy lên | SMS |
|---|---|---|
| 200 | 22%, 98,2% (97,2–98,6), 95,8% | 20%, 97,5% (96,4–98,5), 92,9% |
| 1.000 | 15%, 98,7%, 94,6% | 11%, 98,6%, 90,2% |
| 3.000 | 13%, 98,8%, 93,9% | 8%, 98,7%, 89,2% |

## 3a. Đổi nguồn (20 lần, trung vị)

| | đúng | AUC | confidence cũ → mới | đi nhanh, sai | có sàn từ quen |
|---|---|---|---|---|---|
| Enron 1.000 → SMS | 20% (đoán nhãn đông: 87%) | 0,68 | 0,73 → 0,60 | 35%, 71% | 34%, 71% |
| SMS 1.000 → Enron | 58% (50%) | 0,61 | 0,81 → 0,66 | 50%, 41% | 34%, 35% |

## 3b. Học lại, nhãn thật (24 lần, giá tuần 1 → tuần 8)

| Cách | Enron | SMS | Enron, chân thư ở thư ngắn: tuần 4, 5, 6, 8 |
|---|---|---|---|
| không học lại | 401 | 392 | 1.693 |
| chỉ đẩy lên, 30 | 209 | 200 | 1.426, 393, 248, 167 |
| trộn 24 + 6 | 215 | 203 | 1.524, 509, 325, 162 |
| ngẫu nhiên 30 | 295 | 262 | 1.734, 723, 319, 242 |
| mọi cái đẩy lên | 195 | 185 | 1.415, 392, 213, 164 |

Theo cặp ở tuần 8, "trộn" trừ "chỉ đẩy lên": +6 ±16, +3 ±23, −5 ±17: không thấy khác biệt. "Ngẫu nhiên" đắt hơn 60–90 ở mọi dòng.
Tuần 4 của dòng thư ngắn: sai thật trên đường nhanh 7,4%, tự ước 0,3%.

## 3c. Học lại, nhãn do Gemini gắn (24 lần)

| | Giá tuần 8, nhãn thật | nhãn Gemini | không học lại | nhãn mới bị sai |
|---|---|---|---|---|
| Enron, 30 tin đẩy lên | 209 | 244 | 401 | 7,7% |
| SMS, 30 tin đẩy lên | 200 | 464 | 392 | 11,3% |
| SMS, mọi tin đẩy lên | 185 | 505 | 392 | 12,3% |

SMS, nhãn Gemini trừ không học lại: +72 ±75, đắt hơn 15/24 lần; với mọi tin đẩy lên +113 ±74, 18/24. Với bản 30 tin, "tệ hơn không học lại" nằm sát mức chưa chắc chắn; "mất sạch lợi ích" thì chắc (so với nhãn thật +264 ±55, 24/24). Đi nhanh giảm 77% → 59%, cả hệ (gate + Gemini) đúng 97,6% → 95,4%.

## Dự đoán và thực tế

| Dự đoán | Thực tế | |
|---|---|---|
| 1. Enron: 200 thua, 1.000 ngang; SMS ngang | Enron 1.000 vẫn thua ở mọi lần rút; SMS model thua rõ | sai một nửa |
| 2. Đổi nguồn gần đoán mò; sàn chặn phần lớn | Đúng vế đầu; sàn gần như vô dụng từ Enron sang SMS | sai vế sau |
| 3. Hệ ghép ngang model, gọi khoảng 20% | Hơn model ở 72% và 100% số lần, gọi 20–22% | tốt hơn đoán |
| 4. B: F1 hơn ít nhất 0,1, dưới 85% | Hơn 0,07; 80,7% | đúng một nửa |
| 5. Ổn định: đẩy lên ngang hoặc hơn ngẫu nhiên | Hơn rõ | đúng |
| 6. Chân thư: đẩy lên hồi phục chậm hơn trộn | Không chậm hơn | sai |
| 7. Tự ước của "chỉ đẩy lên" lệch nhiều nhất | Mọi cách đều mù như nhau trong tuần sự cố | sai |
| 3c. Enron đắt hơn 20–40; SMS mất gần hết hoặc tệ hơn | +35; mất hết | đúng |

## Giới hạn

- Một model, một prompt. Kết quả SMS có thể khá hơn nếu prompt nói rõ bối cảnh; chưa thử.
- Enron và SMS spam là dữ liệu công khai lâu năm, model có thể đã thấy.
- "Lỗi dồn một phía làm hỏng gate" là giải thích khớp số đo; chưa có đối chứng cùng tỉ lệ lỗi mà rải đều.
- Chân thư do mình dựng. Chưa thử loại lỗi mới không bao giờ bị đẩy lên.
