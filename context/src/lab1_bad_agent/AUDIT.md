# Audit agent Lab 1

Chạy agent: `python lab1_bad_agent/agent.py` (từ thư mục `context/src`), rồi điền từng mục dưới đây.
Mỗi mục ghi **con số hoặc bằng chứng** (dán vài dòng output), không ghi cảm tưởng.

- Run: `runs/...`
- Model: ...
- Số lượt: ...   Tổng chi phí: ...

## 1. Ghi lại payload một lượt giữa cuộc hội thoại

Lệnh: `python tools/show_turn.py --turn <N>`

Lượt đã chọn: ...
Nhận xét (payload gồm những gì, cái gì chiếm chỗ):

## 2. Năm con số

Lệnh: `python tools/count_sections.py --turn <N>` và `python tools/count_sections.py --all`

| phần | token | % |
|---|---|---|
| system | | |
| tools | | |
| history | | |
| retrieved | | |
| current | | |

Phần nào lớn nhất? Phần nào tăng nhanh nhất qua các lượt?

## 3. Giá trị động trong system prompt

So system prompt của hai lượt liền nhau (`show_turn.py --turn 1` và `--turn 2`).
Những chỗ khác nhau giữa hai lượt:

Những chỗ không đổi giữa các lượt nhưng vẫn không nên nằm ở system prompt (vì sao):

## 4. Danh sách tool: lượt 1 so với lượt cuối

Lượt 1: ...
Lượt cuối: ...
Thay đổi ở lượt nào? Hậu quả với cache là gì?

## 5. Mục lớn nhất trong lịch sử

Message số ..., role ..., ... ký tự (khoảng ... token).
Model thật sự cần bao nhiêu phần trong đó để trả lời?

## 6. Mục tiêu đang nằm ở đâu

Vị trí của nhiệm vụ trong mảng messages ở lượt cuối: message số ... trên tổng ...
Có ... token nằm giữa nhiệm vụ và đuôi cửa sổ.

## 7. Cache

Lệnh: `python tools/usage_report.py`

Tổng cached: ...   hit%: ...
Lượt nào có cached > 0? Giải thích vì sao các lượt còn lại bằng 0, chỉ ra đúng nguyên nhân từ bước 3 và 4.

## Kết luận

Ba thay đổi sẽ làm ở Lab 2, xếp theo mức tiết kiệm dự kiến:

1.
2.
3.

Câu trả lời cuối của agent có đúng không? (đáp án đúng: tự kiểm bằng `python lab1_bad_agent/fake_web.py <url>`)
