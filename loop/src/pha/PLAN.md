# Bước 1: Phá bộ khung

**Câu hỏi:** bộ khung filter, loop, fallback của bài hỏng ở đâu, trước khi đưa model thật vào?

Chạy từ thư mục này, không gọi mạng, $0:

```
python hybrid.py                     # nguyên bản của bài
python pha.py                        # mọi ca phá
python pha.py --thu api "nội dung"   # đưa một cảnh báo của bạn qua hybrid.py
```

## Lựa chọn và lý do

- **`hybrid.py` chép nguyên văn từ bài.** `pha.py` thay hằng số và `model_next_step` từ bên ngoài, nên lỗi thấy được là của bài, không phải do mình sửa code.
- **Lối ra đọc từ dòng code chạy cuối cùng** (`sys.settrace`). Kết quả trả về không cho biết fallback xảy ra vì lặp, vì tiền hay vì hết lượt.
- **Tách tiền thật khỏi tiền hybrid nghĩ là đã tiêu.** Model giả tự khai giá mỗi lượt; hybrid chỉ cộng hằng số `COST_PER_TURN`. Cả hai đều là số giả định.
- **Mỗi ca có hai phần.** `doan` là dự đoán hybrid ra ở đâu, viết trước khi chạy. `muon` là điều một hệ đúng phải thoả. Bước 2 import `CAC_CA` và dùng `muon` làm test.
- **Thêm ba ca ngoài README:** model ném lỗi, model trả `None`, cảnh báo thiếu trường. Ý số 1 nói "mọi lối ra", mà exception cũng là một lối ra.
- **Ngưỡng tự đặt:** A,B,A,B phải bị nhận ra trong 4 lượt, tức sau một chu kỳ lặp trọn vẹn. Tiền được phép lố đúng một lượt, vì gọi xong mới biết giá.
