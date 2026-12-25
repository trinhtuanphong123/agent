# Bước 3: Đo một judge

**Câu hỏi lớn:** mười nhãn, khớp từ tám trở lên, có đủ để tin một judge không? Và một judge được chỉnh theo cách của bài có bắt được phần code bỏ sót không?

```
python moc.py                 # mốc 8/10, tính chính xác. $0
python cham.py sua v1 --lan 3 # chấm lô sửa bằng một rubric (gọi model)
python cham.py H              # khoá: rubric cuối và rubric cũ, đúng một lần trên lô H
python bang_do.py             # mọi bảng, có nhan.txt thì so thêm với nhãn người. $0
```

## Lựa chọn và lý do

- **Làm khi chưa có nhãn.** `CLAUDE.md` nói người học không phải điều kiện để làm tiếp. Judge chấm trước, phán quyết được lưu; nhãn đến sau thì nối vào mà không gọi lại model. Tới lúc đó, mọi con số chỉ nói judge khớp với **đáp án của Claude**.
- Rubric chỉ được sửa trên lô sửa: bài nộp của `ban1` ở F (16) và G (47), tổng 63 bài, 27 sai theo đáp án.
- Lô chấm: 29 bài `ban1` ở lô H, 12 sai. `cham.py H` từ chối chạy lần hai.
- Mọi rubric nhận cùng đầu vào: cảnh báo, các dòng agent đã đọc, bài nộp. Chỉ phần tiêu chí đổi.
- `cu` là rubric `moi` của Module 2 (nhiều tiêu chí, hỏi "đúng không"). `v1` trở đi hỏi đúng một câu: bằng chứng có đủ để chốt không.
- Tối đa ba lần sửa sau `v1`, mỗi lần xuất phát từ lỗi thấy trên lô sửa. Không đưa ví dụ lấy từ lô sửa vào rubric.
- Chấm lại 3 lần trên lô sửa để xem dao động.
- Mốc để so: `checker_chung_cu` (code). Riêng G đã được dùng khi viết checker này nên trên lô sửa nó có lợi thế.
- Chọn rubric cuối: số bài sai bắt được trừ số bài đúng bị từ chối oan, tính theo tỉ lệ, cao nhất trên lô sửa.

## Dự đoán, viết trước khi gọi model

1. `cu` trên lô sửa: bắt dưới 15% bài sai, từ chối oan gần 0, như Module 2.
2. `v1` (chỉ câu hỏi): bắt 20–40%, từ chối oan dưới 10%.
3. Rubric cuối trên lô sửa: bắt 70–85%, từ chối oan 10–20%.
4. Trên H, tỉ lệ bắt giảm so với lô sửa khoảng 10–20 điểm.
5. Judge cuối không hơn check bằng code về tổng thể, nhưng bắt được ít nhất một bài code bỏ sót.
6. Dao động: dưới 5% số bài đổi ý qua 3 lần chấm, ở mọi rubric.

## Thêm sau khi chấm lô H, trước khi chạy phần này

Rubric không đổi nữa. Cho `v4` chấm mọi bài đã được cho qua của bản khoẻ (3 lần chạy trên lô H), tức các bài đã lọt qua checker bằng code. Câu hỏi: đặt judge sau checker thì bắt thêm được gì, từ chối oan bao nhiêu? Đây là cùng các cảnh báo với lô H nên không phải mẫu độc lập.

Dự đoán: bắt 2 trên 6 bài sai, từ chối oan 1–3 bài.
