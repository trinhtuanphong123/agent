# Bước 1: Kết quả

Model giả, tất định, $0. Tái hiện: `python pha.py`.

Dự đoán nằm ở trường `doan` của từng ca trong `pha.py`. Cả 13 ca đều khớp. Khớp hết không có gì lạ: code ngắn, đọc là lần ra được, và một số ca đã được chạy nháp lúc viết trang bài học. Giá trị của bước này là danh sách ca tái hiện, không phải điểm dự đoán.

## Nguyên bản

| Cảnh báo | Lối ra | Gọi model |
|---|---|---|
| 1. cron, backup OK | bộ lọc | 0 |
| 2. Timeout ở /sync | checker, lượt 1 | 1 |
| 3. 502 từ payments | lặp, rồi fallback | 2 |

Thêm một cảnh báo mà bộ lọc nhận ra thì tổng vẫn là 3 lần gọi. Bài bảo "con số đó giảm"; thứ giảm là số lần gọi **trên mỗi cảnh báo** (1,00 xuống 0,75), không phải tổng.

## Các ca phá

| Ca | Lối ra | Gọi | Tiền giả định | Hệ đúng phải | Đạt |
|---|---|---|---|---|---|
| `MAX_TURNS = 0` | hết lượt | 0 | $0 | về fallback | có |
| Sai y hệt, thiếu một ô | lặp | 2 | $0.04 | fallback, tối đa 2 lượt | có |
| Sai y hệt, đủ hai ô | checker | 1 | $0.02 | không cho qua | **không** |
| Điền `unknown` / `investigate further` | checker | 1 | $0.02 | không cho qua | **không** |
| Mỗi lượt sai một kiểu | hết lượt | 3 | $0.06 | fallback, tối đa 3 lượt | có |
| A,B,A,B; 20 lượt | tiền | 6 | $0.12 | nhận ra trong 4 lượt | **không** |
| A,B,A,B; 20 lượt, bỏ trần tiền | hết lượt | 20 | $0.40 | nhận ra trong 4 lượt | **không** |
| Lượt thật tốn $0.50, hằng số vẫn $0.02 | hết lượt | 3 | $1.50 | dừng ngay sau lượt vượt trần | **không** |
| Như trên, khai đúng giá | tiền | 1 | $0.50 | dừng ngay sau lượt vượt trần | có |
| Model ném lỗi mạng | chết | 1 | | về fallback | **không** |
| Model trả `None` | chết | 1 | | về fallback | **không** |
| Cảnh báo thiếu `source` | chết | 0 | $0 | về fallback | **không** |
| cron báo backup FAILED | bộ lọc | 0 | $0 | không đóng | **không** |

9 trên 13 ca không đạt. Các ca do mình chọn để phá, nên tỉ lệ này không nói gì về việc hybrid hay hỏng tới mức nào.

## Lỗ hổng, đầu vào cho bước 2

1. **Checker chỉ xem ô có chữ hay không.** Chẩn đoán sai, hoặc `unknown`, vẫn qua ở lượt 1.
2. **Kiểm tra lặp đứng sau checker**, nên chỉ chạy khi câu trả lời thiếu ô. Bài bảo cho model trả mãi một câu sai rồi xem nó thoát ở lượt 2. Điều đó chỉ đúng nếu câu sai ấy thiếu ô. Đủ ô thì nó thoát ở lượt 1 như một thành công.
3. **Kiểm tra lặp chỉ so hai lượt liền nhau**, không thấy A,B,A,B.
4. **Trần tiền cộng một hằng số**, không cộng chi phí thật. Lượt tốn $0.50 vẫn được tính là $0.02, tiêu $1.50 với trần $0.10.
5. **Với hằng số của bài, trần tiền không bao giờ chạm tới:** 3 lượt × $0.02 = $0.06. Với 3 lượt, nó chỉ bớt được lượt nào khi mỗi lượt đắt hơn $0.05; ở $0.04 và $0.05 nó có kích hoạt, nhưng đã là lượt cuối. Tiền kiểm sau khi gọi, nên luôn có thể lố một lượt.
6. **Exception không về fallback.** Vòng lặp ngoài cũng không bắt lỗi: đặt cảnh báo thiếu `source` ở vị trí 2 trong 4, chỉ cảnh báo đầu được xử lý.
7. **Bộ lọc tin nguồn hơn nội dung.** Mọi thứ từ `cron` đều bị đóng, kể cả backup thất bại, và không để lại dấu vết nào khác một ca vô hại.
8. **`via` chỉ ghi `fallback`, không ghi lý do.** Lặp, hết tiền, hết lượt trả về kết quả giống hệt nhau. Bài khuyên theo dõi `via` làm chỉ số sức khoẻ, nhưng nhìn vào đó không biết phải sửa gì.

Lỗ hổng 1 và 7 nguy hiểm hơn các cái còn lại vì kết quả trông như thành công. Các cái khác thì tốn tiền hoặc chết lộ ra ngay.

**Chưa thử:** vế thứ hai trong điều kiện của bộ lọc (`"finished ok" in message`), để dành cho người học. Nếu bước 2 bắt đầu mà chưa ai thử thì thêm một ca cho nó trước khi vá bộ lọc.

## Kết luận cho bảng ý chính

- **Ý 1, đúng có điều kiện.** Đúng với ba lối ra viết sẵn (lặp, tiền, hết lượt), kể cả `MAX_TURNS = 0`. Sai khi có exception.
- **Ý 2, đúng có điều kiện.** Chỉ khi câu trả lời bị checker từ chối và hai lượt liền nhau giống hệt.
- **Ý 3, đúng có điều kiện, còn chờ bước 2.** Phải cộng chi phí thật, và vẫn lố được một lượt. Chưa biết giá thật mỗi lượt.

Model thật có hay trả lời đủ ô mà sai, hay có lặp y hệt không thì bước này không trả lời được. Đó là việc của bước 2.
