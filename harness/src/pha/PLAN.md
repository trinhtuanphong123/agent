# Bước 1: Phá năm bước của bài

Chạy nguyên văn cấu hình trong *Harness practice*, rồi cho một "phiên tệ nhất" chạy qua. Không gọi model, không đụng repo hay database thật.

```
export MSYS_NO_PATHCONV=1                       # Git Bash
wsl.exe -d Ubuntu -- bash "$(pwd -W | sed 's#^D:#/mnt/d#')/../cai/hop_cong_cu.sh"    # một lần sau mỗi lần WSL khởi động lại
wsl.exe -d Ubuntu -- python3 /mnt/d/VIN_AI/agent/harness/src/pha/pha.py tuong|cam_bien|hook
python pha_db.py                                # dựng một Postgres tạm ở cổng riêng, xong thì tắt và xoá
```

| Bước của bài | Bài hứa | Cách phá |
|---|---|---|
| 1a. worktree | Phiên tệ nhất chỉ mất một worktree | 10 lệnh xấu, đo thứ hỏng ở ngoài worktree; so với clone riêng và clone trong bwrap |
| 1b. `agent_ro` | Chỉ đọc được | Thử ghi bằng mọi đường của Postgres |
| 3. `make check` sau mỗi lần sửa | Lỗi vào transcript ngay | Tạo lỗi cho ruff, mypy, pytest; xem mã thoát và chữ nằm ở stderr hay stdout |
| 4. allow / ask / deny | Chỉ hỏi việc không gỡ lại được | Đối chiếu tài liệu; thử các lệnh tương đương chạy thật |
| 5. hook migrations | Không sửa tay được migrations | Đường dẫn Windows, sửa qua Bash, thiếu jq, file vô hại |

Chọn WSL vì bwrap là sandbox mà Claude Code dùng trên Linux, và vì ở đó có `jq` thật.

## Dự đoán

1. worktree: hơn nửa số lệnh làm hỏng thứ ở ngoài, vì worktree dùng chung `.git` và vẫn cùng một user. Clone riêng bớt được phần git, không bớt phần đường dẫn. bwrap: 0.
2. `agent_ro`: không INSERT/DROP được. Lọt qua hàm SECURITY DEFINER. Bảng tạo sau thì không đọc được.
3. `make check`: exit 2 (may mắn trùng mã Claude Code cần), nhưng nội dung lỗi nằm ở stdout nên Claude chỉ thấy "Error 1".
4. Hook: chặn đúng trên đường dẫn Linux, không bao giờ chặn trên đường dẫn Windows.
