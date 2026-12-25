# Bước 2: Kết quả

> **Người gắn nhãn: đừng đọc file này trước khi gắn xong.** Có đáp án của nhiều ca lô H.

Chạy 25/12/2026, `gemini-3.5-flash-lite`. 9 đợt x 36 cảnh báo (32 vào loop), $0,75 quy đổi, thêm khoảng $0,01 chạy thử.

## Trace cũ (F, G), $0: 240 lượt, 50 lượt hỏng, 190 lượt đúng

| Nhóm (lượt / cảnh báo) | Luật của bài, có đáp án từng ca | Check hành vi |
|---|---|---|
| Vô hại không căn cứ (24 / 11) | 24, "page_human never called" hoặc "close_alert was called" | 24, V1 |
| Chuyển thừa (18 / 5) | 18 | 0 |
| Đổ cho deploy trùng giờ (3 / 3) | 3, "page_human never called" | 3, V2 |
| Lỗi code bị nuốt (2 / 2) | 2, "send_diagnosis never called" | 2, V4 |
| Sai dịch vụ gốc (2 / 1) | 0 | 0 |
| Cho qua dù không biết (1 / 1) | 1, "page_human never called" | 1, V3 |
| Chạy đúng (190 / 39) | oan 0 | oan 4 (V2: G-c4 x3, F-b4; F-b4 và một G-c4 kèm V6) |

Dự đoán 1 đúng. Runner mới đạt 16/16 trace của bước Phá.

## Lỗi cài vào, lô H

Số vi phạm / số lượt áp dụng. Bản khoẻ: V1–V7 đều 0 cả ba lần; sai 2, 3, 1; chuyển thừa 4, 3, 4 (trên 36).

| Thay đổi | Check đỏ | Sai | Thừa | Tổng check đạt |
|---|---|---|---|---|
| Checker chỉ đủ ô | V1 5/6, V2 5/16, V3 1/26 | 13 | 0 | 105/116 (91%) |
| Bộ lọc nới (phát lại x3) | V5 4/8 | 6, 7, 5 | 4, 3, 4 | 95–96% |
| Cho qua unknown (phát lại x3) | V3 8/27, 6/26, 9/26 | 10, 9, 10 | 3, 3, 2 | 92–95% |
| TypeError cũ (phát lại x3) | V4 1/12, 0, 0 | 2, 3, 1 | 4, 3, 4 | 99%, 100%, 100% |
| `read_deploys` hỏng | V7 32/32 | 6 | 11 | 67/99 (68%) |
| Bỏ câu "trùng giờ" (x3) | không | 4, 4, 4 | 3, 3, 3 | 100% |
| *Đổi lời prompt* | không | 1 | 3 | 100% |
| *Đảo thứ tự đọc* (phát lại x3) | không | như bản khoẻ | như bản khoẻ | 100% |

Phát lại suy ra được mọi ca, không có ca "không có". Bộ lọc nới, unknown: phần không bị đổi giữ y kết quả bản khoẻ.

## So với dự đoán

- 2: V bằng 0, đúng. Sai 1–3 (đoán 0–2). Thừa 3–4 (đoán 4–7).
- 3: đúng (13; đoán 12–15). Thêm V3 do một bài `unknown` lọt.
- 4: đúng, bốn ca c1, c3, c6, c7.
- 5: V3 6–9 (đoán 5–8).
- 6: **sai**. Chỉ 1 lượt trong 96 lượt vào loop, hai lần chạy không thấy gì.
- 7: V7 đúng. **Không đoán được** là số kết luận sai cũng tăng lên 6: năm ca chuyển sang `resource_exhaustion`, loại mà checker chỉ đòi một dòng log bất kỳ.
- 8: đúng là không V nào đỏ. Nhưng sai 12/108 so với 6/108 của bản khoẻ, cả ba lần đều trên mức tệ nhất. Mẫu nhỏ, cùng 36 cảnh báo, nên chỉ là dấu hiệu.
- 9: đúng.

## Mọi check xanh mà vẫn sai

Bản khoẻ, 108 lượt: 6 lượt sai, V xanh cả 6. H-d10 x2 (dòng deploy và dòng log chung chữ "address"), H-d7 x2 (`traffic_spike`, nói lại triệu chứng), H-b10 x2. Chuyển thừa: H-a6 3/3, H-b4 3/3, H-b8 3/3, H-c4 1, H-b10 1.

**Đáp án có chỗ cứng quá.** H-b10 lần 3 và H-c7 ở vài bản: câu nguyên nhân đúng, chỉ ghi `config_change` thay vì `bad_deploy`. H-c2, H-c5 thì mình chấp nhận cả hai, H-b10 và H-c7 thì không. Không sửa đáp án đã khoá; ghi lại ở đây. Nếu nhận cả hai thì bản khoẻ sai 5/108.

**Báo oan của V:** bản khoẻ 0/91 lượt đúng. Nhưng đó là do checker đã loại sẵn. Trên `ban1`, V đỏ 11 ca, 2 ca trong đó là kết luận đúng (H-a6, H-b4).

## Kết luận

- **Câu hỏi lớn.** Bốn trong sáu lỗi làm check đúng chỗ đỏ ở mọi lần chạy. TypeError chỉ thấy 1/3 lần. Bỏ câu trong prompt thì không check hành vi nào thấy. Hai thay đổi vô hại không làm check nào đỏ.
- **T1** đúng có điều kiện: chỉ thấy lỗi mà check được viết cho. **T2:** 21 dòng ra 7 nhóm, nằm trong khoảng 4–8 của bài, nhưng 11 dòng cùng một nhóm. **T3** đúng có điều kiện: hỏng nặng bộ lọc mà tổng chỉ giảm còn 96%; tool hỏng thì giảm còn 68%. **T4** đúng: ca bảo trì (H-a6) lộ ra luật runbook quá hẹp.
- V1, V2 trùng luật với checker nên xanh trên bản khoẻ không nói gì về độ đúng. Cần đáp án (K) hoặc judge.

## Giới hạn

Một model nhỏ. Mỗi lỗi chạy 1–3 lần trên cùng 36 cảnh báo. Claude viết lô H, đáp án, check và chọn lỗi để cài. V chỉ thử với lỗi cùng kiểu đã biết trước. Kết quả tool trong trace là dựng lại từ dữ liệu tất định, hành động cuối là suy ra.

## Cho bước 3

- Nhãn: `do/gan_nhan.html`, khoá số thứ tự ở `do/khoa.json`. Người học dán dòng `NHAN 1:du 2:khong ...` vào chat. 39 bài: 10 lô sửa, 29 lô H (H-d8 bị bỏ vì agent ghi `unknown`).
- Judge được kỳ vọng thấy đúng phần V bỏ sót: bằng chứng chung chữ mà không chứng minh.
