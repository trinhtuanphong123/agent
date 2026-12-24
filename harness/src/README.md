# Module 4 — Harness: thực hành

**Trạng thái (24/12/2026):** đã có trang lý thuyết `noi-dung/index.html` (gộp The Office và The Four Rings) và một thử nhanh về hook. Chưa có kế hoạch lab.
**Việc kế tiếp:** lấy bài gốc *Harness practice*, đọc `huong-dan-lab.md`, rồi lập kế hoạch lab ở phiên mới.

## Các ý chính và mức đã kiểm

| # | Ý trong bài | Đã biết | Còn phải kiểm |
|---|---|---|---|
| 1 | Tài nguyên container đáng 6 điểm | Khớp nguồn Anthropic; từ 1 lên 3 lần thì điểm chưa tăng rõ (p = 0,40) | Không đo được ở đây |
| 2 | Chỉ đổi harness: 52,8 lên 66,5 | Khớp nguồn LangChain; không nêu số lần chạy hay bài để riêng | Đổi harness trên triage của Module 2 có tăng điểm không |
| 3 | Nemotron ngang Opus nhờ harness | Khớp, nhưng là lần tốt nhất; thường 0,84 và 0,86, chưa chỉnh đã 0,80 | |
| 4 | 93% lời xin phép được duyệt | Khớp; bài sau của Anthropic ghi 97%; không nêu cỡ mẫu | |
| 5 | Dựng từ ngoài vào trong | Lập luận, không có số đo | Cho model giả làm bậy, đếm thiệt hại khi bỏ từng vòng |
| 6 | Hook ép được "never push to main" | **Đo ra khác**: xem dưới | |
| 7 | Lời dặn bị quên, hook thì không | Tài liệu Claude Code nói CLAUDE.md không phải cấu hình bắt buộc | Đo tỉ lệ model trong `.env` quên một lời dặn |

## Thử nhanh: hook chặn push lên main

`python thu_hook/thu_hook.py` (khoảng 15 giây, không gọi model, chỉ dùng thư mục tạm). Chạy trên Windows với Git Bash, `jq` được thay bằng một script lấy cùng trường.

- 12 lệnh đổi được `main`: hook gốc chặn 4, lọt 8. Remote tự từ chối cập nhật vào `main`: lọt 0.
- 4 lệnh vô hại: hook gốc chặn nhầm 3.
- PATH không có `jq`: hook gốc cho qua `git push origin main` (exit 0), bản vá chặn (exit 2). Bản vá không bịt 8 lệnh kia.

Các lệnh được chọn để dò lỗ, nên 4/12 không phải tỉ lệ ngoài đời. Chưa thử hook bên trong Claude Code; hành vi theo mã thoát lấy từ tài liệu chính thức.
