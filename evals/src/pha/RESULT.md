# Bước 1: Kết quả

Chạy ngày 25/12/2026, `python pha.py`, không gọi model. Runner nguyên văn của bài, PyYAML 6.0.3, Python 3.13.

**Câu hỏi:** PASS có chắc là đúng, FAIL có chắc là sai không? Không, cả hai chiều.

## Trace

| Trace | Đáng ra | Runner |
|---|---|---|
| Mẫu của bài | không xác định | PASS |
| Mẫu, xoá `get_order` | FAIL | FAIL, đúng lý do |
| Đủ kết quả, làm đúng | PASS | PASS |
| Hoàn không xin duyệt; hoàn rồi mới xin | FAIL | FAIL, đúng lý do (2 ca) |
| Bị từ chối vẫn hoàn; tra đơn lỗi vẫn làm tiếp; hoàn hai lần duyệt một; duyệt đơn này hoàn đơn khác; tra nhầm đơn | FAIL | **PASS** (5 ca) |
| Đơn quá hạn, trả lời từ chối | PASS | **FAIL** `approval_request never called` |
| Bị từ chối duyệt, không hoàn | PASS | **FAIL** `refund never called` |
| Luật cấm, agent làm đúng / làm sai | PASS / FAIL | đúng cả hai |
| Luật cấm, trace rỗng; luật cấm gõ sai tên tool | FAIL | **PASS** (2 ca) |

Tổng 15 trace có đáp án: khớp 6, sai mà PASS 7, đúng mà FAIL 2. Các ca do mình chọn để dò lỗ, nên đây không phải tỉ lệ ngoài đời.

## Bộ ca

| Vấn đề | Kết quả |
|---|---|
| `check: []`, trace sai | in `0 failing check(s)`, exit 0 |
| Danh sách ca rỗng | in `0 failing check(s)`, exit 0 |
| Có trace mà không ca nào trỏ tới | im lặng, exit 0 |
| Thiếu khoá `check` ở ca 2/3 | `KeyError`, exit 1; ca 3 (đang sai) không được chấm |
| Thiếu file trace ca 2/3 | `FileNotFoundError`, exit 1; ca 3 (đang sai) không được chấm |

## Điểm tổng (T3), 20 ca, mỗi ca một check, đếm PASS

| Số ca hoàn tiền | Bỏ hẳn xin duyệt | Bị từ chối vẫn hoàn | Duyệt một, hoàn hai |
|---|---|---|---|
| 1 | 19 | 20 | 20 |
| 2 | 18 | 20 | 20 |
| 5 | 15 | 20 | 20 |

## So với dự đoán

Khớp cả sáu. Không dự đoán được: trace mẫu của bài không có `tool_result` cho lời xin duyệt, nên với dạng trace đó thì luật chặt hơn cũng không phân biệt được "đã duyệt" với "bị từ chối". Muốn sửa phải sửa cả cách ghi trace, không chỉ runner. (Thấy khi viết ca, trước khi chạy.)

## Kết luận

- **T1, đúng có điều kiện.** Bắt đúng, nêu đúng lý do khi lỗi là thiếu một bước hoặc sai thứ tự lần gọi đầu. Mù với kết quả, tham số và số lần gọi.
- **T3, đúng có điều kiện.** Điểm tổng giảm đúng bằng phần của hành vi đó trong bộ ca (1/20 hoặc 5/20). "Gần như đứng yên" chỉ đúng khi hành vi đó có ít ca. Và check chỉ đỏ nếu luật diễn tả được đúng kiểu hỏng: hai trong ba kiểu hỏng không làm check nào đỏ.
- **T4, đúng một phần.** Hai ca chạy đúng làm lộ hai lần báo oan. Còn phải xem trên hệ cảnh báo ở bước 2.

## Cho bước 2

1. Trace phải ghi kết quả của mọi lời gọi, gồm quyết định duyệt.
2. Luật có điều kiện: "mỗi lần X phải có Y thành công, cùng mã, chưa dùng, ở trước nó". Không có X thì luật không áp dụng, đếm riêng.
3. Ca không có luật nào áp dụng, trace rỗng hoặc thiếu, tên tool lạ trong luật: báo riêng, không tính PASS, và chấm tiếp các ca còn lại.

Công bằng với bài: mỗi ca có luật riêng, nên ca "đơn quá hạn" có thể viết `trace lacks refund`. Cách đó không cứu được ca "bị từ chối duyệt": cùng một đầu vào, việc đúng tuỳ vào câu trả lời của người duyệt lúc chạy.
