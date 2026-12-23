# Bước 2: Kết quả

## Bản đầu, lô sửa (F)

**Dự đoán (viết trước khi chạy):** 16 ca vào loop, checker không từ chối ca nào, vì model luôn điền đủ ô. Trong số được cho qua, khoảng 6 ca sai, phần lớn ở kiểu d (không đủ bằng chứng). Kiểu b gần như đúng hết.

**Số đo:** 16 ca vào loop, checker cho qua cả 16, từ chối 0. Đúng 11, sai 5: cả năm ca kiểu d (hai ca đổ cho deploy trùng giờ, ba ca ghi "benign"). Kiểu b và c đúng 10/10. Model không lần nào dùng `unknown`, dù prompt dặn.

**Lệch:** đoán 6, ra 5, đúng chỗ. Không đoán được là lỗi dồn hết vào một kiểu.

## Sửa 1: đòi mã bằng chứng có thật (ban2)

Chấm lại cùng bộ kết quả (`cham_lai.py`, $0): chặn 0/5 ca sai, từ chối oan 1/11 (F-b4). Model dẫn mã thật, chỉ là mã đó không chứng minh điều nó nói. Không chạy thật bản này: checker không từ chối thêm ca sai nào thì đường đi cũng như bản đầu.

## Sửa 2: chứng cứ theo loại kết luận (ban3), và sửa 3: nói lý do từ chối (ban4)

Chấm lại cùng bộ kết quả: sửa 2 chặn 5/5, từ chối oan 1/11 (vẫn F-b4).

**Dự đoán khi chạy thật (lô F, mỗi bản 1 lần):**
- ban3: 5 ca d về fallback, phần nhiều vì lặp hoặc hết lượt; 1–2 ca đúng bị chuyển thừa vì model không biết mình thiếu gì.
- ban4: ít chuyển thừa hơn. Rủi ro: model biết luật rồi thì tìm cách nộp cho vừa luật, nên có thể có 1–2 ca d lọt lại.

**Số đo:**

| | ban1 | ban3 | ban4 |
|---|---|---|---|
| Checker cho qua | 16 | 10 | 11 |
| Trong đó sai | 5 | 0 | 0 |
| Chuyển thừa | 0 | 1 (F-b4) | 0 |
| Token TB mỗi ca vào loop | 6.116 | 9.576 | 7.640 |

F-b4 ở ban1 bị từ chối oan vì model chép sai một mã (`L-01a6c-1`, mã thật `L-01a6c`). Ở ban3 nó chỉ nghe "Not accepted" nên loay hoay tới hết lượt.
Lệch: đoán ban4 để lọt 1–2 ca d, thực tế 0. Mới chạy mỗi bản một lần, trên lô đã nhìn khi sửa.

## Lô chấm (G), ban1 và ban4, mỗi bản 3 lần. Code khoá trước khi chạy.

**Dự đoán:**
- ban1: cho qua cả 16 ca mỗi lần, sai khoảng 5, vẫn dồn ở kiểu d.
- ban4: còn sai 1–2 trên mỗi lần chạy. Chỗ đáng ngờ là `resource_exhaustion` và `traffic_spike`: checker chỉ đòi một dòng log hay metric bất kỳ, nên đoán bừa hai loại này vẫn lọt. Chuyển thừa 1–2 ca.

**Số đo (48 lượt ca vào loop mỗi bản = 16 ca x 3 lần):**

| | ban1 | ban4, chạy lần đầu | ban4, sau khi sửa lỗi code |
|---|---|---|---|
| Checker cho qua | 48 | 24 | 23 |
| Trong đó sai | **23** (7, 8, 8) | 1 | **1** (1, 0, 0) |
| - sự cố thật bị ghi là vô hại | 8 | 0 | 0 |
| - kiểu d vẫn được cho qua | 15/15 | 0/15 | 0/15 |
| Chuyển người trực đúng (kiểu d) | 0 | 15 | 15 |
| Chuyển thừa | 0 | 9 | 10 |
| Kiểu b đúng | 15/15 | 13/15 (2 do lỗi code) | 15/15 |
| Token TB mỗi ca vào loop | 5.673 | 7.293 | 7.864 (+39% so với ban1) |

Số dùng để kết luận là cột cuối. Bộ lọc đóng đúng 4/4 ca mỗi lần, không đóng nhầm ca nào.

Chấm lại 48 bài nộp của ban1: đòi mã có thật chặn 1/23, từ chối oan 1/25; đòi chứng cứ theo loại chặn 23/23, từ chối oan 3/25 (cả ba là G-c4).

**Lỗi code của mình:** khi model gọi cùng một tool hai lần trong một lượt, hàm tính dấu vết lặp so hai `dict` và ném `TypeError`. Lõi nuốt lỗi đó thành fallback, 2 lượt ca ở lần chạy đầu. Thấy được nhờ `via` ghi lý do. Đã thêm test, sửa, chạy lại đủ 3 lần, không đổi gì khác. `chay.py` giờ báo to khi có fallback vì exception.

**Lệch so với dự đoán:**
- ban1 sai nhiều hơn đoán (7–8 thay vì 5) vì kiểu c: ba sự cố thật bị ghi "benign" 8 trên 9 lượt. Lô sửa không có dấu hiệu này (c đúng 5/5), nên một lô nhỏ đã cho cảm giác an toàn sai.
- ban4 không lọt vì `resource_exhaustion`/`traffic_spike` như đã ngờ. Ca lọt duy nhất, G-c1, viết nguyên nhân đúng (migration 88) nhưng ghi sai dịch vụ gốc.
- Chuyển thừa nhiều hơn đoán: 3–4 mỗi lần thay vì 1–2.

**Chuyển thừa là gì:** 7 trên 10 là các ca mà ban1 hay ghi "benign" (G-c1, G-c2, G-c3): từ sai im lặng thành có người xem. 3 còn lại là G-c4: ban1 đúng cả ba, ban4 từ chối vì không có dòng deploy nào để dẫn, model bỏ cuộc và ghi `unknown`. Đây là mất thật do checker quá cứng.

**Trần tiền:** $0.01 mỗi ca, ca đắt nhất $0.0085, nên chưa lần nào chạm. Trần lượt luôn tới trước. Toàn bộ bước 2 tốn khoảng $0.52 quy đổi.

## Kết luận

- **Câu hỏi lớn:** với checker của bài, 23/48 kết quả được cho qua là sai. Với checker đòi chứng cứ theo loại, 1/23.
- **Ý 4, đúng có điều kiện.** Model không gọi được "xong" thay checker, nhưng checker chỉ xem hình thức thì model qua được mà không cần cố lách.

## Giới hạn

- Một model nhỏ, 16 ca vào loop, 3 lần. Ba lần chạy trên cùng 16 ca, không phải 48 ca độc lập.
- **Mình viết cả dữ liệu lẫn checker.** Luật "nhắc chung một từ riêng" và "có chữ runbook" hợp với dữ liệu này một phần vì dữ liệu được viết như vậy. Log ngoài đời bừa hơn. Con số 1/23 không mang sang chỗ khác được; cách làm thì có thể.
- **Đáp án kiểu d khắt khe.** Với sự cố tự hết, ghi "benign, theo dõi thêm" là câu trả lời có người sẽ chấp nhận. Bỏ hẳn kiểu d, ban1 vẫn sai 8 trên 33.
- Chưa tách được tác dụng của "nói lý do từ chối": ban3 và ban4 chỉ so một lần trên lô sửa, khác nhau ở đúng một ca.
