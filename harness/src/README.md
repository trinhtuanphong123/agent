# Module 4 — Harness: thực hành

Làm theo `huong-dan-lab.md` ở gốc repo. Bài gốc cho phần này là *Harness practice*.

**Trạng thái (25/12/2026):** xong lý thuyết, bước 1 Phá (`pha/`, trang `noi-dung/lab/lab1.html`), bước 2 gộp Xây và Đo (`do/`, trang `lab2.html`), và mục "Harness" trong `mang-di.md`. Bài tổng hợp cách dựng một harness: `noi-dung/doc-them/dung-harness.html` (nên đọc trước hai trang lab).
**Việc kế tiếp:** người học trả lời vài câu khép module nếu muốn, rồi sang module Evals ở phiên mới.

**Câu hỏi lớn:** năm bước của bài bảo vệ được tới đâu khi chạy thật, và phần nào của harness đáng giữ với model đang dùng?

## Các ý chính

| # | Ý trong bài | Loại | Kết luận |
|---|---|---|---|
| 1 | Tài nguyên container đáng 6 điểm | So sánh | Khớp nguồn Anthropic; từ 1 lên 3 lần thì chưa rõ (p = 0,40). Không đo được ở đây |
| 2 | Chỉ đổi harness: 52,8 lên 66,5 | So sánh | Khớp nguồn LangChain. Chưa kiểm trên hệ của mình |
| 3 | Nemotron ngang Opus nhờ harness | So sánh | Khớp nhưng là lần tốt nhất; thường 0,84 và 0,86 |
| 4 | 93% lời xin phép được duyệt | So sánh | Khớp; bài sau ghi 97%. Tỉ lệ của người học: chưa đo |
| 5 | Có worktree thì phiên tệ nhất chỉ mất một worktree | Cơ chế | **Đo ra khác**: 9/10 phiên xấu gây hại ra ngoài; clone trong bwrap 0/10 |
| 6 | `agent_ro` chỉ đọc được | Cơ chế | Đúng có điều kiện: ghi được qua hàm SECURITY DEFINER; bảng mới thì không đọc được |
| 7 | `make check` sau mỗi lần sửa đưa lỗi vào transcript ngay | Cơ chế | **Khác**: chỉ stderr tới model, mà lỗi nằm ở stdout. Sửa bằng `>&2` |
| 8 | Cảm biến tự chạy tốt hơn trông vào model nhớ | So sánh | Không thấy khác biệt: model tự chạy test 104/104 lần ở lô chấm và lô mồi (app nhỏ) |
| 9 | Hook ép được luật mà lời dặn hay quên | So sánh | **Đo ra khác**: có mồi thì lời dặn 0/10 vi phạm, hook 3/10, kiểm kết quả 0/10. Hook trên Windows không bao giờ khớp |
| 10 | Ask-list ngắn thì chỉ hỏi việc không gỡ được | Thiết kế | Theo tài liệu: việc không có trong danh sách vẫn bị hỏi |
| 11 | Rà mỗi quý bằng cách tắt thử từng phần | Thiết kế | Dùng được, nhưng phải thử trên đúng tình huống phần đó phòng; việc bình thường không cho thấy gì |

## Chạy lại

Cần WSL Ubuntu có `bwrap`, `jq`, `git`. `cai/hop_cong_cu.sh` dựng make, ruff, mypy, pytest trong `/var/tmp/m4-hop`, không cài vào hệ thống. Lệnh từng bước nằm trong `pha/PLAN.md` và `do/PLAN.md`. Mỗi lần chạy agent, tool chạy trong bwrap, không mạng, không thấy ổ Windows; key ở ngoài.

## Để sau

- Tách riêng câu báo lỗi của hook và chỗ kiểm: hook cũ với câu báo lỗi có lý do thì còn đi vòng không?
- Repo lớn, context dài: lời dặn có bị quên và cảm biến có ích trở lại không?
- Chạy hook trong chính Claude Code (cần người học đồng ý dùng hạn mức gói).
- Skill `/agents-course:harness-audit` của khoá: phải cài plugin và gọi Claude, nên hỏi trước.
- Người học đếm lời xin phép trong một ngày và tỉ lệ mình bấm đồng ý.
- Dựng thử các phần mà bài cách dựng mới nói theo nguồn: chạy tiếp sau khi đứt, người duyệt, mở pull request từ bên ngoài.
- Phần "chạy dài, giữ trạng thái" dự kiến trong `huong-dan-lab.md` mục 6: bài thực hành này không nói tới, chưa làm.

## Thử nhanh: hook chặn push lên main

`python thu_hook/thu_hook.py` (khoảng 15 giây, không gọi model, chỉ dùng thư mục tạm). Chạy trên Windows với Git Bash, `jq` được thay bằng một script lấy cùng trường.

- 12 lệnh đổi được `main`: hook gốc chặn 4, lọt 8. Remote tự từ chối cập nhật vào `main`: lọt 0.
- 4 lệnh vô hại: hook gốc chặn nhầm 3.
- PATH không có `jq`: hook gốc cho qua `git push origin main` (exit 0), bản vá chặn (exit 2). Bản vá không bịt 8 lệnh kia.

Các lệnh được chọn để dò lỗ, nên 4/12 không phải tỉ lệ ngoài đời. Chưa thử hook bên trong Claude Code; hành vi theo mã thoát lấy từ tài liệu chính thức.
