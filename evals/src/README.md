# Module 5 — Evals: thực hành

**Trạng thái (25/12/2026):** đã có trang lý thuyết `noi-dung/index.html` (gộp Two Kinds of Checks và Judges and Golden Sets, thêm phần cần thiết của LLM as Judge). Chưa làm lab, chưa có kế hoạch lab. Không gọi model cho trang này.
**Việc kế tiếp:** người học đọc trang. Sau đó lấy bài gốc về thực hành evals, đọc `huong-dan-lab.md`, rồi lập kế hoạch lab ở phiên mới.

## Các ý chính và mức đã kiểm

Mức: **đã đo** (có số trong repo), **khớp nguồn** (đối chiếu bản gốc, không tự đo), **khác nguồn**, **kinh nghiệm** (không tìm thấy số đo), **chưa kiểm**.

| # | Ý trong bài | Mức | Đã biết | Đưa vào lab? |
|---|---|---|---|---|
| 1 | End-to-end báo có lỗi, behavioural chỉ ra lỗi ở đâu | Khớp nguồn (Google) | Chưa đo việc nó giúp tìm lỗi nhanh hơn | **Nên:** cài sẵn vài lỗi vào agent triage, xem mỗi loại check bắt được lỗi nào |
| 2 | Behavioural check là code nên đáng tin | Đã đo, đúng có điều kiện | Code áp luật đều, nhưng luật "trích dẫn có thật" chỉ chặn 1/23 bài sai; luật theo loại bằng chứng chặn 23/23, oan 3/25 | Đã có ở Module 2; dùng lại làm mốc |
| 3 | Đừng bắt đúng một trình tự gọi tool | Khớp nguồn (Anthropic), bài gốc không nói | | Có thể: đếm số lần chạy đúng bị check trình tự từ chối, chấm lại trace cũ, $0 |
| 4 | Tầng nhanh khoảng 5 giây | Kinh nghiệm | Chấm 47 bài bằng code: dưới 1 giây | Không |
| 5 | Điểm tổng che mất hành vi hỏng | Đã đo một ca, theo chiều ngược lại | Tự chẩn đoán đúng 25 → 22 trên 48, trong khi đóng sai 23 → 1 | Đã đủ |
| 6 | Judge phải so với nhãn người, tính riêng từng nhóm | Đã đo | Judge bắt 6/66 bài sai, nhận 75/75 bài đúng, khớp chung 57% | **Nên:** chỉnh một judge trên phần sửa, chấm một lần trên phần cất riêng |
| 7 | Judge dao động khi chấm lại | Khớp nguồn (Airbnb: 3/4 tham chiếu khác nhau, judge lệch khoảng 1%); ở đây đo ra khác | Chấm lại 3 lần, số bài đổi ý trên 47: `tu_xem` 1, `moi` 0, `moi_luat` 1. Ổn định mà vẫn sai | **Nên:** đo thêm phần tham chiếu do model viết |
| 8 | Lưu tham chiếu và phán quyết | Khớp nguồn (Airbnb) | Cho khả năng so sánh, không làm judge đúng hơn | Gộp vào ý 7 |
| 9 | 50–100 ví dụ | Khác nguồn về cách dùng | Airbnb: để kiểm judge. Husain: khoảng 100 mỗi loại lỗi. Anthropic: 20–50 ca để thử agent | Không đo trực tiếp |
| 10 | 3–5 judge hơn 20–30 judge | Khớp nguồn, không có số đo | | Không |
| 11 | Một câu hỏi, tiêu chí cụ thể thì judge tốt hơn | Đã đo phần tiêu chí | Thêm luật bằng lời: 6/66 → 40/66, từ chối oan 0/75 → 9/75 | Gộp vào ý 6 |
| 12 | Thiên lệch vị trí, độ dài, bài của mình | Khớp nguồn (MT-Bench 2023, Airbnb) | Chưa đo ở đây | Có thể: độ dài và vị trí thử rẻ. Thiên vị bài của mình cần model thứ hai, phải hỏi người học |
| 13 | Judge thuận theo ý định được kể | Chưa kiểm | | Có thể, rẻ |
| 14 | Độ tự tin model báo không phải xác suất đúng | Đã đo trên model phân loại, chưa trên judge | Module 3: Jev nói 92,1% đúng 60,6%; classifier nói 0,64 đúng 99,6% | Có thể, gộp vào ý 6 |
| 15 | Golden set phải có ca hỏng, ca hỏng thật thành ca cố định | Khớp nguồn (Google, Airbnb) | Module 2, kiểu "vô hại giả": lô đầu đúng 5/5, lô sau sai 8/15 | Dùng các ca này làm golden set đầu tiên |
| 16 | Golden set cũ dần, lấy mẫu 5% mỗi ngày | Khác nguồn về con số | 5% nằm trong kịch bản Airbnb ghi là hư cấu; việc lấy mẫu liên tục thì có thật. Module 3: gate tự ước sai 0,3%, thật 7,4% | Có thể: phát thêm kiểu cảnh báo mới, xem bao lâu golden set nhận ra |
| 17 | "Half the time", ba tháng, sáu tháng, 84% → 71% | Kinh nghiệm hoặc minh hoạ | | Không |

Ưu tiên khi chọn lab: ý 6, ý 1, rồi ý 7.

## Dùng lại được

- 48 bài nộp của bản đầu, đáp án và ba bộ luật: `loop/src/triage/`. Phán quyết của model: `context/src/runs/*-m2-do-cham.json`.
- Đếm lại số bài đổi ý từ các file đó không tốn tiền: nhóm theo `kieu`, `ma`, `lan_nop`, xem `nhan` có đổi giữa các lượt không.

## Cần nhớ khi lập kế hoạch

- Dữ liệu và luật ở Module 2 đều do Claude viết. Judge trong phép đo cũ cùng model với agent.
