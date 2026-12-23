# Bước 2: Xây hệ thật

**Câu hỏi lớn:** trong những kết quả được checker cho qua, bao nhiêu cái vẫn sai?

```
python test_loi.py ban1        # ca của bước Phá, model giả, $0
python du_lieu.py F-b1         # xem dữ liệu một ca
python chay.py ban1 F          # chạy thật một lô
python chay.py --xem ban1 F-c1 # diễn biến một ca
```

## Lựa chọn và lý do

- **Đáp án viết trước khi chạy**, ở `dap_an.py`. Agent và checker không import file này. Ca nào có hai cách gọi tên hợp lý thì chấp nhận cả hai.
- **Chấm bằng hai trường có danh sách đóng** (`service`, `cause_type`), không cần model chấm. Câu chữ của `cause` không được chấm.
- **Prompt nói rõ tiêu chuẩn chấm**: bằng chứng phải nối với triệu chứng, trùng giờ là chưa đủ, không biết thì ghi `unknown`. Nếu không nói thì lỗi ở kiểu d là do đề, không phải do model.
- **Một lượt = một lần gọi model**, kể cả lượt đi đọc bằng chứng, nên trần phải cao hơn 3 của bài. Đặt 6, chạy thử 3 ca thì 2 ca hết lượt khi mới đọc xong hai dịch vụ (model đọc mỗi lượt một nguồn), nên nâng lên 12 trước khi chạy cả lô. Đây là chỉnh thông số, không tính vào ba lần sửa.
- **`evidence_ids` có trong form nộp ngay từ bản đầu nhưng không ai kiểm.** Nhờ vậy có thể đem checker mới chấm lại đúng bộ kết quả cũ.
- **Kiểm tra lặp so với mọi lượt trước** và tính cả lời gọi tool, nên bắt được A,B,A,B.
- **Lỗi nhà cung cấp:** lõi đưa về fallback như lúc vận hành, nhưng script thí nghiệm dừng cả lô, để lỗi quota không lẫn vào số đo.
- **Tiền:** Gemini 3.5 Flash-Lite, $0.30 vào và $2.50 ra mỗi triệu token (Paid Tier, tra 24/12/2026 ở ai.google.dev/gemini-api/docs/pricing). Chạy trên Free Tier nên đây là tiền quy đổi. Không trừ phần cache.
- **Tối đa ba lần sửa**, mỗi lần một thứ, chỉ nhìn lô F. Lô G chỉ chạy ở cuối.
