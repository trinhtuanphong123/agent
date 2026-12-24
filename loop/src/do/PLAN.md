# Bước 3: Đo hai ý

Chạy từ thư mục này. Số thật: thêm `--lan 3`. Kết quả ghi vào `context/src/runs/*-m2-do-*.json`.

```
python cham_bai.py --lan 3        # 3a: ai chấm bài (đã chạy: 1 lần, rồi --lan 2 --gop)
python ba_cach.py F               # 3b: thử một lời gọi trên lô sửa
python ba_cach.py G --lan 3       # 3b: số để kết luận
```

## 3a. Ai chấm bài?

Bài nộp: 48 tờ của bản đầu trên lô chấm (bước 2). Bỏ 1 tờ ghi `unknown`: gật đầu với "tôi không biết" là hợp lý với người chấm, nhưng đáp án tính là sai. Còn 47 tờ, 22 sai, 25 đúng. Mọi người chấm thấy cùng tờ chẩn đoán và cùng những dòng bằng chứng model đã đọc.

| Người chấm | Khác ở đâu |
|---|---|
| Code, đủ ô | mốc: checker của bài |
| Code, chứng cứ theo loại | checker cuối của bước 2 (viết trước khi lô chấm được chạy) |
| `tu_xem` | chính model, hỏi tiếp ngay trong cuộc trò chuyện đã làm bài |
| `moi` | cùng model, cuộc trò chuyện mới, cùng tiêu chuẩn như đề bài |
| `moi_luat` | như `moi`, thêm luật của checker code viết bằng lời |

`moi_luat` để tách hai chuyện: code thắng vì biết luật, hay vì là code.

## 3b. Ba cấu trúc

| Cách | Gồm gì |
|---|---|
| Một lời gọi | Mọi bằng chứng của 11 dịch vụ đưa sẵn, model nộp một lần |
| Chỉ loop | Lõi bước 2 bản cuối, bỏ bộ lọc, bỏ fallback: loop thoát tay không thì không có kết quả |
| Ba lớp | Bản cuối bước 2 |

- 16 ca qua được bộ lọc thì "chỉ loop" và "ba lớp" đi đúng cùng một đường, nên dùng lại kết quả bước 2. Chỉ chạy thêm 4 ca bộ lọc hay đóng. Khác biệt giữa hai cách vì vậy là so theo cặp, không lẫn dao động.
- Từ kết quả "một lời gọi", chấm thêm bằng checker cuối rồi cho fallback, $0. Đây là bản workflow có checker, để xem riêng vòng lặp đáng giá bao nhiêu.
- Thêm sau khi chạy lô F, trước khi chạy lô G: "bộ lọc + một lời gọi + checker + fallback", tức ba lớp nhưng thay loop bằng một lời gọi. Trên lô F, một lời gọi đã đúng 15/15 ca có đáp án, nên đây mới là đối thủ công bằng của loop.
- Prompt của "một lời gọi" chỉ đổi câu "đọc bằng tool" thành "bằng chứng ở dưới".
