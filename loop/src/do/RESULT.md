# Bước 3: Kết quả

## 3a. Ai chấm bài?

**Dự đoán (viết trước khi chạy), trên 22 tờ sai và 25 tờ đúng:**

| Người chấm | Chặn đúng | Từ chối oan |
|---|---|---|
| `tu_xem` | dưới 3 | 0 |
| `moi` | khoảng 8 | 2 |
| `moi_luat` | khoảng 16 | 4 |

Code đã biết từ bước 2: đủ ô 0/22 và 0/25; chứng cứ theo loại 22/22 và 3/25.

**Số đo.** Người chấm là model chạy 3 lần trên cùng 47 tờ (66 lượt tờ sai, 75 lượt tờ đúng):

| Người chấm | Chặn đúng | ca c (vô hại giả) | ca d (thiếu bằng chứng) | Từ chối oan | Token mỗi tờ |
|---|---|---|---|---|---|
| Code, đủ ô | 0/22 | 0/8 | 0/14 | 0/25 | 0 |
| `tu_xem` | 2/66 (1, 0, 1) | 0/24 | 2/42 | 0/75 | 1.499 |
| `moi` | 6/66 (2, 2, 2) | 0/24 | 6/42 | 0/75 | 777 |
| `moi_luat` | 40/66 (13, 14, 13) | 6/24 | 34/42 | 9/75 | 872 |
| Code, chứng cứ theo loại | 22/22 | 8/8 | 14/14 | 3/25 | 0 |

**Lệch:** `moi` kém xa dự đoán (2 mỗi lần thay vì 8). Hai loại kia gần đúng.

**Đọc ra gì:**
- Hỏi model "đúng chưa" gần như bằng không hỏi, dù trong cuộc trò chuyện cũ hay mới, dù đã nói là gật thì không ai xem lại nữa.
- Đưa luật cho model thì khá hơn nhiều, nhưng nó áp luật không đều: luật ghi "vô hại phải dẫn runbook", vậy mà ở G-c1 và G-c3 nó vẫn gật 6/9 lượt mỗi ca, G-c2 gật cả 6. Khác biệt nằm giữa các tờ, không phải giữa các lượt chấm: ở G-c1 và G-c3, hai tờ được gật cả 3 lượt, một tờ bị từ chối cả 3 lượt; tính trên 47 tờ chỉ 1 tờ (G-d4) đổi ý khi chấm lại (đếm lại 25/12/2026). Cùng luật đó, code không bỏ sót ca nào.
- Oan của `moi_luat` và của code là cùng một ca, G-c4. Lỗi này nằm ở luật, không ở người thi hành.
- Vì sao cuộc trò chuyện mới không giúp mấy: chưa đo. Giả thuyết: cùng model đọc cùng bằng chứng thì hiểu nhầm giống nhau, và lời chẩn đoán viết sẵn kéo nó theo.

## 3b. Ba cấu trúc

**Dự đoán (viết trước khi chạy trên lô G, 60 lượt = 20 cảnh báo x 3):**
- Một lời gọi: rẻ nhất trong các cách có gọi model cho mọi ca, khoảng 3.500 token. Kiểu b đúng gần hết. Kiểu d sai gần hết như bản đầu bước 2. Thêm checker và fallback thì gần bằng ba lớp.
- Chỉ loop: 4 ca vặt bị checker từ chối vì không có dòng runbook nào để dẫn, nên phần lớn ra tay không. Tốn hơn ba lớp khoảng 25%.
- Ba lớp: 0 bỏ sót, như bước 2.
- Bộ lọc + một lời gọi + checker + fallback (thêm sau khi thấy lô F): ngang ba lớp về số ca sai, rẻ bằng một phần ba tới một phần tư.

**Số đo trên lô G, 60 lượt mỗi cách:**

| | Một lời gọi | Một lời gọi + checker + fallback | Bộ lọc + một lời gọi + checker + fallback | Chỉ loop | Ba lớp |
|---|---|---|---|---|---|
| Chẩn đoán đúng, hoặc đóng đúng | 37 | 22 | 34 | 22 | 34 |
| Chuyển người, đúng | 0 | 15 | 15 | 0 | 15 |
| Chuyển người, thừa | 0 | 23 | 11 | 0 | 10 |
| Cho qua mà sai | 15 | 0 | 0 | 1 | 1 |
| Bỏ sót sự cố | 8 | 0 | 0 | 0 | 0 |
| Tay không | 0 | 0 | 0 | 37 | 0 |
| Token mỗi cảnh báo | 2.119 | 2.119 | 1.715 | 8.840 | 6.291 |
| USD mỗi 1.000 cảnh báo | 0,88 | 0,88 | 0,71 | 3,30 | 2,40 |

Trên lô F, một lời gọi (chưa có checker) đúng 15/15 ca có đáp án và sai 5/5 ca d, giống hệt bản đầu dùng loop.

**Lệch:** một lời gọi rẻ hơn đoán (2.100 token thay vì 3.500). Chỉ loop tốn hơn ba lớp 41% thay vì 25%, vì bốn ca vặt lại là những ca tốn nhất: 12.744 token mỗi ca, cao hơn trung bình ca khó (7.864).

**Đọc ra gì:**
- Bỏ loop, giữ nguyên các lớp khác: kết quả tương đương (34 đúng, 15 chuyển đúng, 11 chuyển thừa, 0 sai so với 34, 15, 10, 1), token còn 27%. Chênh 1 ca không nói lên gì. Ở bài này loop không mang lại thêm gì đo được.
- Thứ giữ an toàn là checker và fallback: bỏ chúng thì một lời gọi sai 23/60, đúng con số của bản đầu dùng loop.
- Bộ lọc không làm hệ an toàn hơn, nó cắt phần chi phí và phần gọi người thừa cho ca vặt.
- 12 lượt ca vặt ra tay không ở "chỉ loop" là hệ quả của luật runbook cộng với dữ liệu ca vặt không có dòng runbook. Đây là điều mình tự đặt, không phải phát hiện về model.
- Với 16 ca vào loop, loop tốn 7.864 token, một lời gọi 2.145: gấp 3,7 lần. Gần con số 4 lần của Anthropic nhưng là trùng hợp: số này phụ thuộc bằng chứng dày bao nhiêu và model đọc mấy lượt.

**Khi nào loop mới thắng (ước tính, chưa đo):** chi phí một lời gọi tăng theo số dịch vụ, còn loop chỉ đọc vài dịch vụ. Hoà vốn khi lượng bằng chứng nhiều lên khoảng bốn lần, tức cỡ vài chục dịch vụ với log ngắn như ở đây. Log thật dài hơn nhiều nên điểm đó tới sớm hơn. Ngoài chi phí, có những bằng chứng không lấy sẵn được.

**Điểm hoà vốn của bộ lọc:** một lời gọi cho mọi cảnh báo tốn 2.119, ba lớp tốn 7.864 x (1 - tỉ lệ lọc). Ba lớp chỉ rẻ hơn khi lọc được trên 73%.

Tổng bước 3: khoảng $0.31 quy đổi, tính cả lần chạy thử lô F.

## Giới hạn

Như bước 2: một model nhỏ, 16 cảnh báo lặp 3 lần, dữ liệu và luật do mình viết. Riêng 3b: toàn bộ bằng chứng của 11 dịch vụ chỉ khoảng 1.500 token, nhỏ hơn hẳn hệ thật. Kết luận "không cần loop" chỉ đúng ở cỡ này.
