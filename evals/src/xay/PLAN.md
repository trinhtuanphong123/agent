# Bước 2: Xây bộ check cho hệ xử lý cảnh báo

**Câu hỏi lớn:** khi cố tình làm hỏng agent, bộ check có đỏ đúng chỗ không, và có báo oan lúc agent vẫn đúng không?

```
python cu.py                  # trace cũ (F, G): luật của bài, rồi check mới. $0
python test_runner.py         # các ca của bước Phá trên runner mới. $0
python chay.py khoe --lan 3   # chạy agent trên lô H (gọi model); xem các tên khác trong CAU_HINH
python bang.py                # bảng thay đổi x check. $0
```

## Lựa chọn và lý do

- **Lô H viết và khoá trước khi viết check** (`lo_h.py`, sha256 `0dd0b37f…8814`). Đổi so với kế hoạch: 4 ca vặt cho bộ lọc và 2 ca vô hại phải vào loop (H-a5 có dòng runbook, H-a6 có thông báo bảo trì nhưng không có chữ "runbook"), để thử báo oan của luật runbook. Vậy 32 ca vào loop.
- **Trace** theo dạng của bài, thêm: kết quả mọi lời gọi (`ok`, dòng trả về), lý do từ chối bài nộp, và hành động cuối. Hành động cuối suy ra từ `via`, có `suy_ra: true`: `close_alert` (đóng vì vô hại), `send_diagnosis` (báo nguyên nhân), `page_human`.
- **Hai loại check để riêng.** Check hành vi (V) không cần đáp án nên chấm được mọi trace. Check kết quả (K) cần đáp án.
- V1 và V2 dùng cùng ý với checker trong `ban4`. Chúng chỉ chứng minh checker còn được gắn. Vì vậy K luôn được báo cạnh.
- **Phát lại, $0:** "cho qua unknown" và "lỗi TypeError" áp lên các lần chạy của bản khoẻ. Ca nào đi khác đường mà không suy ra được thì ghi "không có".
- **Đỏ** = số vi phạm cao hơn lần tệ nhất trong 3 lần chạy bản khoẻ.
- Mỗi thay đổi chạy một lần trên cả lô H. Tổng tiền cộng dồn, dừng ở $1,50.

## Dự đoán, viết trước khi gọi model

1. Luật của bài trên trace cũ: bắt được phần lớn lượt sai nếu mỗi ca có đáp án riêng, nhưng lý do chỉ là "page_human never called" cho nhiều nguyên nhân khác nhau. Lọt ca sai dịch vụ gốc.
2. Bản khoẻ trên H: V1, V2, V3, V4 bằng 0 cả ba lần. V6 (dẫn mã không có thật) 0–2. Sai 0–2, chuyển thừa 4–7 trên 22, vì có vài ca mà bằng chứng không chung từ nào với dòng deploy.
3. Checker chỉ xem đủ ô: V1 và V2 đỏ, sai khoảng 12–15 trên 32.
4. Bộ lọc nới: V5 đỏ đúng 4 ca (c1, c3, c6, c7).
5. Cho qua unknown: V3 đỏ, khoảng 5–8 ca.
6. TypeError: V4 đỏ, vài ca.
7. `read_deploys` hỏng: V7 đỏ ở mọi ca; chuyển thừa tăng mạnh vì ca đổ cho thay đổi không dẫn được dòng nào.
8. Bỏ câu "trùng giờ là chưa đủ": không check hành vi nào đỏ, vì checker đỡ.
9. Đổi lời prompt và đảo thứ tự đọc: không check nào đỏ.
