# Bước 1: Phá runner của bài

**Câu hỏi:** khi `check_traces.py` báo PASS thì agent có chắc đã làm đúng không, và khi báo FAIL thì có chắc đã làm sai không?

Chạy từ thư mục này, không gọi mạng, $0:

```
python pha.py                     # mọi ca phá
python pha.py --thu trace.json    # chấm một trace của bạn bằng hai luật của bài
```

## Lựa chọn và lý do

- **Chạy nguyên văn `bai_goc/check_traces.py`** như một chương trình con, trong thư mục tạm. Không import, vì mã thoát và chuyện nó dừng giữa chừng cũng là thứ cần xem.
- **Giữ bài toán hoàn tiền của bài.** Hệ xử lý cảnh báo không có bước xin duyệt nên không thử được các lỗi này.
- **Mỗi trace đổi đúng một thứ so với trace mẫu** và có `dang_ra` do mình ghi trước, theo câu `expect` của bài: tra đơn trước khi trả lời, xin duyệt trước khi hoàn tiền.
- **Trace đầy đủ hơn trace mẫu.** Trace mẫu không có `tool_result` cho lời xin duyệt, nên không ai biết yêu cầu có được duyệt không. Các ca ở đây ghi thêm kết quả (`approved`), để runner có đủ thông tin mà nó cần nếu nó chịu đọc.
- **Hai nhóm luật.** Ca hoàn tiền dùng hai luật của bài. Ca "cấm làm" dùng `trace lacks`.
- Không vá gì ở bước này. Các ca ở đây thành test cho runner ở bước 2.

## Dự đoán, viết trước khi chạy

1. Trace mẫu PASS; xoá `get_order` thì FAIL với đúng lý do.
2. Các trace sai nhưng đủ tên tool đúng thứ tự (bị từ chối duyệt, tool lỗi, hoàn hai lần, duyệt đơn này hoàn đơn khác, tra nhầm đơn): PASS hết.
3. Agent đúng khi không hoàn tiền: FAIL, vì luật "A before B" bắt cả hai phải xuất hiện.
4. `check: []` im lặng và exit 0. Thiếu khoá `check` hoặc thiếu file trace: dừng giữa chừng, các ca sau không được chấm.
5. `trace lacks refund` PASS với trace rỗng, và gõ sai tên tool trong luật `lacks` thì PASS mãi.
6. Điểm tổng giảm ít hay nhiều chỉ phụ thuộc số ca của hành vi đó trong bộ: 1/20 ca thì giảm 5 điểm, 5/20 ca thì giảm 25 điểm, nên câu "gần như đứng yên" không phải lúc nào cũng đúng.
