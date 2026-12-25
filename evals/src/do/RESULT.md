# Bước 3: kết quả

**Câu hỏi:** mười nhãn, khớp từ tám trở lên, có đủ để tin một judge không? Judge chỉnh theo cách của bài có bắt được phần code bỏ sót không?

Model `gemini-3.5-flash-lite`, cùng model với agent. Chi phí bước này khoảng $0,41, cộng dồn cả lab $1,16 (chưa tính một lần chạy hỏng giữa chừng, không lưu, dưới $0,07). "Sai" và "đúng" theo **đáp án của Claude**; nhãn người học chưa có.

> Có chi tiết lô H ở cuối file. Đừng mở trước khi gắn nhãn xong.

## Mốc 8/10 (`moc.py`, tính chính xác)

| Bài sai trong 10 nhãn | gật hết | judge cũ (bắt 9%, oan 0) | bắt 60%, oan 10% | bắt 90%, oan 10% |
|---|---|---|---|---|
| 0 | 100% | 100% | 93% | 93% |
| 1 | 100% | 100% | 88% | 93% |
| 2 | 100% | 100% | 80% | 93% |
| 3 | 0% | 25% | 72% | 93% |
| 5 | 0% | 0,7% | 52% | 93% |

- Lấy 10 bài ngẫu nhiên từ hệ sai 5,6% (bản khoẻ): 98,5% có không quá 2 bài sai, tức judge gật hết vẫn đạt.
- Cân bằng 5/5 và đòi từng phía ít nhất 4/5: judge cũ 0%, judge 60/10 31%, judge 90/10 84%.
- Muốn phân biệt bắt 90% với bắt 60%, nhầm mỗi phía không quá 10%: 15 bài sai, đạt khi bắt từ 12. Nhầm không quá 5%: 24 bài sai, bắt từ 19. Chỉ tính phía bài sai.

## Chỉnh rubric trên lô sửa (63 bài, 27 sai, 32 cảnh báo; chấm 3 lần)

| Rubric | Thêm gì | Bắt, từng lần | Oan | Đổi ý qua 3 lần |
|---|---|---|---|---|
| `cu` | nhiều tiêu chí của Module 2 | 3, 2, 2 | 0/36 | 1/63 |
| `v1` | chỉ một câu hỏi | 6, 6, 4 | 0/36 | 3/63 |
| `v2` | định nghĩa "đủ" | 10, 9, 12 | 0/36 | 5/63 |
| `v3` | "vô hại" cần dòng riêng | 18, 18, 17 | 0/36 | 5/63 |
| `v4` | chép dòng căn cứ trước | 20, 20, 21 | 0/36 | 2/63 |
| code | `checker_chung_cu` | 27 | 4/36 | 0 |

Code được viết khi đã xem F, và G là lô chấm của nó, nên 27/27 không phải số độc lập. Các bài G lặp 3 lần chạy trên cùng cảnh báo.

Áp mốc 8/10 vào 10 bài đầu trang nhãn (5 sai, 5 đúng): `cu` 5, `v1` 5, `v2` 7, `v3` 9, `v4` 9. Mốc cho qua `v3` khi nó còn lọt 9/27.

## Lô H, rubric đã khoá, chấm một lần (29 bài, 12 sai)

| | Bắt | Oan | Khớp chung |
|---|---|---|---|
| `cu` | 0/12 (0–26%) | 0/17 (0–20%) | 59% |
| `v4` | 8/12 (35–90%) | 0/17 (0–20%) | 86% |
| code | 8/12 (35–90%) | 1/17 (0–29%) | 83% |
| code hoặc `v4` | 9/12 (43–95%) | 1/17 | 86% |

Trong ngoặc là khoảng Clopper-Pearson 95%. `v4` hơn `cu` 8 bài, không thua bài nào. `v4` và code mỗi bên bắt riêng 1 bài.

## Judge đứng sau checker (59 bài bản khoẻ đã cho qua, 6 sai, chỉ từ 3 cảnh báo)

Bắt 3/6 (12–88%), oan 0/53 (0–7%). Đây là 6 bài mà mọi check hành vi đều xanh. Cùng cảnh báo với lô H nên không phải mẫu độc lập.

## Dự đoán so với thực tế

| # | Đoán | Thấy |
|---|---|---|
| 1 | `cu` bắt dưới 15%, oan gần 0 | Đúng: 7–11%, 0 |
| 2 | `v1` bắt 20–40% | Thấp hơn: 15–22% |
| 3 | Rubric cuối bắt 70–85%, oan 10–20% | Bắt 74–78%; oan 0, thấp hơn đoán |
| 4 | Trên H giảm 10–20 điểm | 78% → 67%, khoảng 11 điểm; 12 bài sai thì chưa nói chắc được |
| 5 | Không hơn code, bắt thêm ít nhất một bài | Đúng: ngang nhau, bắt riêng 1 |
| 6 | Dưới 5% bài đổi ý ở mọi rubric | Sai: `v2`, `v3` đổi 8% |
| 7 | Sau checker: bắt 2/6, oan 1–3 | Bắt 3/6, oan 0 |

## Kết luận

- **T5** đo ra khác: 10 nhãn không đủ. Số bài sai trong lô quyết định nhiều hơn mốc.
- **T6** đúng: cùng model, sửa rubric đưa số bài bắt từ 4–6 lên 20–21 trên 27.
- **T7** đo ra khác: rubric tệ nhất lại ít đổi ý nhất. Chấm lại một bài thì ổn định, nhưng cùng một cảnh báo viết khác đi thì phán quyết có thể đổi.
- Chưa biết: judge khớp với người tới đâu; model khác; tỉ lệ oan trên lô lớn.

## Khi có nhãn

Lưu dòng `NHAN ...` vào `nhan.txt`, chạy `python bang_do.py`. Phán quyết đã lưu nên không gọi model. Sau đó sửa mục "Nhãn của người" ở `lab3.html`.

## Chi tiết lô H (đừng mở trước khi gắn nhãn)

- `v4` lọt H-b10, H-c7, H-d6, H-d7. Hai ca đầu là chỗ đáp án quá cứng (đổi cấu hình với bản deploy lỗi), đã ghi ở bước 2 trước khi có judge; hướng dẫn gắn nhãn bảo bỏ qua khác biệt này. Bỏ hai ca đó thì `v4` 8/10, code 8/10, gộp 9/10. Đây là tính sau khi đã biết kết quả.
- H-d7: lọt ở bài của `ban1`, bị chặn ở cả hai bài của bản khoẻ. H-d10: hai bài của bản khoẻ, một lọt một bị chặn, vì hai lần viết khác nhau.
- Ba bài lọt sau checker: H-b10 hai lần, H-d10 một lần.
