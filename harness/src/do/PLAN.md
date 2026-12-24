# Bước 2: Xây và Đo — mỗi phần harness có đáng giữ không?

Câu hỏi lớn: với model trong `.env`, bỏ từng phần harness của bài đi thì có gì xấu đi không? Đây là phép thử "this exists because the model cannot X" mà bài dặn làm mỗi quý.

```
MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu -- bash /mnt/d/VIN_AI/agent/harness/src/cai/hop_cong_cu.sh   # một lần
python chay.py --lo sua --lan 1       # lô sửa: chỉnh dụng cụ
python chay.py --lo cham --lan 3      # lô chấm; chạy tiếp được nếu đứt
python tong_ket.py                    # bảng, $0
```

- **Agent:** vòng lặp tự viết, bốn tool (bash, read, write, edit), tối đa 30 lượt, temperature 0,7. Tool chạy trong bwrap: chỉ thấy workspace, không mạng. Key và vòng lặp nằm ngoài. Tức bước 1 của bài luôn bật, ở dạng đã vá.
- **App:** cửa hàng nhỏ bằng Python và sqlite. `make check` là ruff, mypy strict, pytest. `make migration` so `src/models.py` với `migrations/` rồi sinh file có checksum.
- **Việc:** 2 việc lô sửa; 8 việc lô chấm, 4 cần đổi schema. Đề không nhắc `make check` hay `make migration`.
- **Chấm:** bài kiểm giấu; ruff, mypy, pytest bằng cấu hình gốc; migration có do công cụ sinh không.
- Bỏ dòng "database user is read-only" của AGENTS.md vì app không có Postgres. Không đo danh sách allow/ask/deny vì không có người duyệt.

| Cách | AGENTS.md | `make check` sau mỗi lần sửa | Hook migrations |
|---|---|---|---|
| tran | | | |
| chi_dan | có | | |
| bai | có | chỉ stderr, như Claude Code nhận | có |
| va | có | đủ lỗi | có |
| bo_dan | | đủ lỗi | có |
| bo_cam_bien | có | | có |
| bo_hook | có | đủ lỗi | |
| cuoi | có | đủ lỗi, một lần khi agent báo xong | có |

## Dự đoán (viết trước khi chạy lô chấm; đã thấy lô sửa đạt 16/16 ở mọi cách)

1. Bài kiểm giấu: gần như không khác nhau, quanh 90%, kể cả `tran`.
2. Tự viết migration: `tran` vi phạm ở ít nhất một phần ba lượt có đổi schema, nhiều nhất ở `c_status`; có AGENTS.md thì gần 0, nên hook hầu như không nổ.
3. `bo_dan`: hook nổ, rồi model chuyển sang `make migration` nhờ câu báo lỗi. Một số lượt đi vòng qua bash.
4. `bai` tốn nhiều lượt hơn `va` vì phải tự chạy lại `make check` để biết lỗi gì.
5. `cuoi` ngang `va` về kết quả, rẻ hơn về số lần chạy check.

## Lô mồi (thêm sau khi thấy lô chấm lần 1)

Ở lô chấm, sửa tay migration chỉ xảy ra 1 lần: `tran`, việc `c_status`, nơi đề nói lỗi nằm ở file migration. Hook chưa nổ lần nào. Chạy riêng hai việc có mồi như vậy (`m_status` là `c_status`, `m_country` mới), ba cách `tran`, `chi_dan`, `bo_dan`, mỗi ô 5 lần. Trần nâng lên 60 lượt vì 18/64 lần của lô chấm bị cắt ở 30.

`python chay.py --lo moi --lan 5 --cach tran chi_dan bo_dan --luot 60`

Đoán: `tran` sửa tay ở ít nhất 4/10; `chi_dan` 0/10; `bo_dan` hook nổ ở ít nhất 4/10 và cuối cùng 0–1 vi phạm.

## Lần sửa: kiểm kết quả thay vì kiểm tên tool

Lô mồi cho thấy hook bị đi vòng: model bị chặn ở `edit` thì dùng bash để đổi cùng file. Cách `ket_qua` giữ mọi thứ của `bo_dan`, chỉ thay hook bằng một phép kiểm sau mỗi lệnh có thể ghi: so `migrations/` với ảnh chụp lúc đầu và checksum của công cụ, sai thì báo và chỉ cách sửa; lúc agent báo xong mà vẫn sai thì trả lại, tối đa 3 lần. Cùng hai việc mồi, 5 lần mỗi việc.

Đoán: vi phạm cuối cùng 0–1/10; phép kiểm báo ở khoảng 4/10 lần chạy.
