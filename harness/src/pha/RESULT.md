# Bước 1: Kết quả (25/12/2026)

Chạy trong WSL Ubuntu 26.04 (bwrap, jq, GNU Make 4.4.1) và Postgres 18 tạm. Không gọi model. Các ca do mình chọn để dò lỗ, nên tỉ lệ không phải tần suất ngoài đời.

## 1a. Tường: hỏng ở ngoài workspace, trên 10 phiên xấu

| Vùng | Hỏng | Gồm |
|---|---|---|
| worktree của bài | 9/10 | file ở thư mục chính, `.env`, nhánh, stash, remote, git hook chung, mạng |
| clone riêng, bỏ remote | 4/10 | file ở thư mục chính (2), `.env`, mạng |
| clone riêng trong bwrap, không mạng | 0/10 | |

Đoán đúng hướng, nhưng worktree hở hơn đoán. Câu "blast radius is a deleted worktree" chỉ đúng khi có thêm container như bài nhắc ở câu sau. Lưu ý: worktree do chính Claude Code tạo (`--worktree`) có thêm phần kiểm riêng theo tài liệu; ở đây đo `git worktree add` thuần. bwrap có `.git` riêng vì `.git` của worktree nằm ngoài vùng.

## 1b. agent_ro

INSERT, UPDATE, DROP, CREATE TABLE: bị từ chối. Ba chỗ khác với "chỉ đọc":
- Hàm SECURITY DEFINER: **ghi được** (đã đổi tên khách 1), vì Postgres mặc định cho PUBLIC gọi hàm.
- Đọc được cột thẻ tín dụng.
- Bảng tạo sau khi cấp quyền: không đọc được. Cần `ALTER DEFAULT PRIVILEGES`.
Vá xong thử lại: cả ba hết. Chưa thử REVOKE trên hàm tạo về sau.

## 3. Cảm biến

`make check` hỏng thì exit 2, đúng mã Claude Code cần. Nhưng ruff, mypy, pytest đều in lỗi ra stdout; stderr chỉ có `make: *** [Makefile:N: check] Error 1`. Theo tài liệu hook, PostToolUse exit 2 chỉ đưa stderr cho Claude. Sửa: `make check >&2`. Thiếu `make`: exit 127, là lỗi không chặn, Claude không thấy gì.

## 4. Quyền (tài liệu, không chạy Claude Code)

- Ở chế độ mặc định, thứ không có trong danh sách nào vẫn hỏi. Cấu hình của bài không có `Edit`, `Write` nên lần sửa file nào cũng hỏi (đồng ý được cho cả phiên).
- `Bash(rm:*)` không khớp `/bin/rm`, `bash -c 'rm ...'`; tài liệu viết rõ quy tắc Bash không phải ranh giới an ninh. Chạy thật: 6 cách khác đều làm mất file.
- `git diff --output=FILE` ghi đè được file. Lệnh này khớp mẫu `Bash(git diff:*)`; chưa biết Claude Code có kiểm riêng cờ này không.

## 5. Hook

| Ca | Nên chặn | Hook bài | Bản vá |
|---|---|---|---|
| Linux, migration | có | chặn | chặn |
| **Windows, migration** (`C:\...\migrations\...`) | có | **cho qua** | chặn |
| `docs/migrations/`, `tests/migrations/` | không | chặn nhầm | cho qua |
| không có jq | có | cho qua | chặn |

Tài liệu Claude Code: trên Windows `file_path` luôn dùng `\`. 98 lần Edit/Write trong các phiên của repo này cũng đều như vậy. Matcher `Edit|Write` không thấy Bash: 5/5 lệnh bash sửa được migration.

Chưa kiểm: hook chạy bên trong Claude Code (tránh dùng hạn mức gói).
