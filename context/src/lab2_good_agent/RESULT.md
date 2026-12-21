# Lab 2 — Kết quả

- Nhà cung cấp / model: `gemini / gemini-3.5-flash-lite` (Free Tier, giới hạn 250,000 input tokens/phút)
- Cách đo: `prefix_check.py`, `usage_report.py`, `show_turn.py`; đúng/sai so với `fake_web.py`.

## Bước 0 — Độ dao động của Lab 1

| run | số lượt | tổng prompt | trang đã fetch (trên 9) | đúng (trên 9) | trang bỏ sót / chưa đọc |
|---|---:|---:|---:|---:|---|
| lab1-bad #1 (`20261220-215340`) | 13 | 208,805 | 7 | 7 | bỏ sót: `marlin/docs/limits`, `osprey/docs/limits` |
| lab1-bad #2 (`20261221-000853`) | 13 (bị cắt 429 ở lượt 14) | 237,722 | 8 | n/a (chưa kịp trả lời) | chưa đọc (bị cắt): `osprey/changelog` (lượt 13 đang gọi `search("Osprey Index changelog")`) |
| lab1-bad #3 (`20261221-001058`) | 12 (bị cắt 429 ở lượt 13) | 214,072 | 8 | n/a (chưa kịp trả lời) | chưa đọc (bị cắt): `osprey/changelog` (lượt 12 đang gọi `search("Osprey Index changelog hybrid search")`) |
| lab1-bad #4 (`20261221-174631`) | 18 | 340,459 | 8 | 8 | bỏ sót: `osprey/docs/limits` (sai Osprey Free = `20,000,000` thay vì `50,000`) |
| lab1-bad #5 (`20261221-174818`) | 17 | 323,690 | 8 | 8 | bỏ sót: `marlin/docs/limits` (sai Marlin Free = `20,000,000` thay vì `250,000`) |

**Nhận xét Bước 0:**
- **Độ dao động trên 3 run trọn vẹn (#1, #4, #5):**
  - Số lượt dao động `13–18` lượt; tổng `prompt` dao động `208,805–340,459` token (trung bình `290,985` token).
  - **Lỗi bỏ sót trang `docs/limits` lặp lại ở `3/3` run trọn vẹn** (#1 sót cả Marlin và Osprey → `7/9`; #4 sót Osprey → `8/9`; #5 sót Marlin → `8/9`). Ở 2 run bị cắt giữa chừng (#2, #3), model đã đọc đủ 3 trang `docs/limits` và đang đi tìm nốt `osprey/changelog` thì bị lỗi 429 cắt ngang.
  - **Mối liên hệ 1-1 giữa bỏ sót và trả lời sai trên 3 run trọn vẹn:** Hễ trang `docs/limits` **được đọc**, model trả lời **đúng 100%** (Kestrel `100,000` ở 3/3 run; Marlin `250,000` ở #4; Osprey `50,000` ở #5). Hễ trang `docs/limits` **bị bỏ sót**, model đều bốc số gây nhiễu gói Pro (`5,000,000` hoặc `20,000,000`) từ trang `pricing`/`changelog` thế vào (ở #4 trong `notes.md` thậm chí còn tự ghi trích dẫn link `osprey/docs/limits` trong bảng dù chưa từng fetch). Vì lỗi bỏ sót xảy ra đều đặn ở `3/3` run trọn vẹn, Bước 3 sẽ có mốc so sánh rất rõ để kiểm tra H1 vs H2.
- **Phát hiện quan trọng ở lượt >10 (bỏ tool khỏi danh sách không chặn được model):** Từ lượt 11, `tools_for_turn()` đã xóa `search` khỏi `TOOLS`, nhưng ở **cả `4/4` run kéo dài qua lượt 11** (#2 lượt 13, #3 lượt 12, #4 lượt 13–14, #5 lượt 11 & 14) model vẫn gọi `search(...)` và `run_tool()` vẫn thực thi vì không kiểm tra quyền.
  - *Bằng chứng đo được cho Bước 2 ("chặn, đừng bỏ"):* Xóa tool khỏi danh sách vừa phá prefix cache, vừa thất bại ngay ở mục tiêu ngăn model gọi tool; chỉ chặn trong `run_tool()` mới kiểm soát được thật.
  - *Ghi chú cho Module 3 (lớp Gate):* Harness đã chạy một tool mà model không được cấp — đây là lỗ hổng của lớp Gate.
  - *(Giả thuyết chưa đo: model vẫn gọi `search` có thể vì lịch sử trước đó chứa nhiều ví dụ gọi `search`.)*
- **Chi phí thứ 5 của context bloat — giới hạn tốc độ (TPM):** Run #2 đốt `237,722` input tokens chỉ trong ~16 giây rồi chết hẳn ở lượt 14 khi vượt trần **250,000 TPM** của Gemini Free Tier; Run #1 thoát được vì chỉ dùng `208,805` tokens trong ~23 giây (< 250,000). Sau khi `llm.py` bổ sung `_retry_wait()`, Run #4 (340K token) và Run #5 (324K token, có 1 lần phải đợi 33s do 429) chạy trọn vẹn nhưng kéo dài `1m27s–2m35s`. Context phình to không chỉ tốn tiền mà còn đụng trần TPM làm chậm hoặc gãy hẳn agent trên gói miễn phí (sẽ đối chiếu lại ở Bước 4).

## Bước 1–4

| bước | run | dự đoán trước khi chạy | số lượt | tổng prompt | dùng lại TB (prefix_check) | tool msg dài nhất (ký tự) | fetch đủ 9 trang? | đúng (trên 9) |
|---|---|---|---:|---:|---:|---:|---|---:|
| Lab 1 | lab1-bad | — | 13 | 208,805 | 0.9% | 23,277 | không (7) | 7 |
| 1. system ổn định | `20261221-230024-lab2-s1` | Có gọi `get_current_time` (lượt 1 hoặc sau khi đọc `kestrel/changelog`); Kestrel = `$49`; `prefix_check`: `system =` mọi cặp, `10->11` lệch `tools` (~0.5%) nếu >10 lượt → TB ~92–94% (hoặc 100% nếu ≤10 lượt) | 15 | 300,280 | 92.9% | 23,277 | không (8, sót `osprey/docs/limits`) | 8 |
| 2. tools cố định | `20261221-233413-lab2-s2` | Tỉ lệ dùng lại TB ~80%; cột `cached` không bị `n/a` do dùng lại được | 14 | 286,005 | 100.0% | 23,277 | có (9/9) | 9 |
| 3. nhắc ở đuôi | `lab2-s3` (3 run: `000750`, `001318`, `001533`) | 2–3/3 run fetch đủ 9/9 và đúng 9/9 (nếu sót 1 trang `docs/limits` thì 8/9); `prefix_check` vẫn `100.0%` mọi cặp; tổng prompt tăng nhẹ so với `lab2-s2` (~290K–330K) do thêm bản nhắc & đọc đủ 9 trang | 13 / 13 / 14 | 259,239 / 259,113 / 303,619 (TB 273,990) | 100.0% (cả 3 run) | 23,277 | có (9/9 ở 3/3 run) | 9 (3/3 run) |
| 4. ra disk | `lab2-s4` (3 run: `003423`, `003551`, `003742`) | Tổng prompt giảm mạnh còn ~45K–75K (dù số lượt tăng ~20–24 do thêm bước `grep`); không còn 429 do trần 250K TPM; đúng `9/9` (trừ rủi ro chạm `MAX_TURNS=25`); không lấy nhầm dòng Pro khi `grep` ra cả 2 dòng | 25 (cắt) / 23 / 22 | 169,245 / 122,653 / 117,045 | 100.0% (cả 3 run) | 6,198 / 5,910 / 5,951 | có (9/9 ở cả 3 run) | n/a / 9 / 9 |
| 4b. `grep` báo nhánh | `lab2-s4b` (3 run: `004609`, `004744`, `004909`) | `3/3` run hoàn thành trong 25 lượt (đúng `9/9`); TB `~1.0–1.2` lần `grep`/trang; tổng prompt ~`60K–115K`; khi `grep` bị cắt, lần `grep` kế tiếp trên cùng file sẽ bỏ/thu hẹp nhánh khớp nhiều nhất | 25 (cả 3 đều chạm trần) | 140,080 / 159,052 / 133,775 | 100.0% (cả 3 run) | 6,453 / 6,352 / 6,090 | có (9/9 ở cả 3 run) | n/a / n/a / 9 trong `notes.md` (thiếu 1 lượt trả lời) |
| 5. bản cuối: nhiều tool/lượt + `MAX_TURNS=40` | `lab2-final` (3 run: `005410`, `005517`, `005627`) | Số lượt tối thiểu ~6–8; hoàn thành 3/3 | 5 / 6 / 6 | 34,924 / 66,503 / 61,671 (TB 54,366) | 100.0% (cả 3 run) | 6,411 / 6,411 / 6,393 | có (9/9 ở cả 3 run) | 9 / 9 / 9 |

## Tiêu chí đạt (bản cuối)

| # | Tiêu chí | Kết quả | Đạt? |
|---|---|---|---|
| 1 | Prefix giữ nguyên | `prefix_check` 100.0% ở mọi cặp lượt, cả 3 run (Lab 1: 0.9%) | đạt |
| 2 | Kết quả tool gọn | tin tool dài nhất 6,411 / 6,411 / 6,393 ký tự, dưới ngưỡng ~8,000 (Lab 1: 23,277) | đạt |
| 3 | Tổng token giảm | tổng prompt TB 54,366 so với 290,985 của Lab 1 (−81%); token không trúng cache TB 27,048 (−91%) | đạt |
| 4 | Đúng 9/9 | 9/9 ở 3/3 run (cả bảng trả lời lẫn `notes.md`) | đạt (n = 3) |
| 5 | Cache thật trúng | Gemini có báo khi trúng: 33K–36K token cache ở run #2 và #3, 12.5K ở run #1 (`hit%` 36–54%) | đạt; số tuyệt đối nhỏ vì run chỉ 5–6 lượt |

## Kết luận

Mỗi chỗ đóng góp bao nhiêu:

Bảng dưới lấy trung bình các run của mỗi bước. "Tính giá" là con số ước lượng: token không trúng cache cộng 25% số token trúng cache. Tỉ lệ 25% là giả định, cần kiểm giá thật của model. Các bước chỉ có 1 run (s1, s2) chỉ là dấu hiệu, chưa phải kết luận.

| bước | lượt TB | tổng prompt TB | không trúng cache TB | "tính giá" TB | chất lượng |
|---|---:|---:|---:|---:|---|
| Lab 1 (3 run trọn vẹn) | 16 | 290,985 | 290,985 | 290,985 | 7–8/9, 3/3 run sót trang |
| 1. system ổn định (1 run) | 15 | 300,280 | 88,758 | ~141,600 | 8/9 |
| 2. tools cố định (1 run) | 14 | 286,005 | 48,219 | ~107,700 | 9/9 |
| 3. nhắc ở đuôi (3 run) | 13.3 | 273,990 | 47,336 | ~104,000 | 9/9 ở 3/3 |
| 4. ra disk (3 run) | 23.3 | 136,314 | 57,457 | ~77,200 | 2/3 run hoàn thành |
| 4b. grep báo nhánh (3 run) | 25 | 144,302 | 59,827 | ~80,900 | 0/3 hoàn thành (chạm trần 25) |
| 5. bản cuối (3 run) | 5.7 | 54,366 | 27,048 | ~33,900 | 9/9 ở 3/3 |

- **System (Bước 1)** là đòn bẩy chi phí lớn nhất khi có cache: tổng prompt gần như không đổi, nhưng phần không trúng cache giảm khoảng 70%. Cái được sửa là khả năng cache, không phải kích thước context.
- **Tools (Bước 2)** làm prefix dùng lại được từ 92.9% lên 100%, và cache không còn rớt về 0 ở lượt 11. Chặn trong `run_tool()` thay vì bỏ tool khỏi danh sách cũng bịt luôn lỗ hổng Gate: harness từng chạy một tool đã bị bỏ.
- **Đuôi (Bước 3)** tác động lên chất lượng, không lên chi phí. Bản nhắc chỉ tốn khoảng 1% token, còn tác dụng thì xem mục H1/H2 bên dưới.
- **Disk (Bước 4)** cắt một nửa tổng prompt và làm tin tool nhỏ đi khoảng 4 lần. Nhưng số lượt tăng gấp đôi (mỗi trang cần fetch + grep), nên phần không trúng cache lại tăng nhẹ, và run bắt đầu chạm `MAX_TURNS`. Bước 4b sửa hành vi grep nhưng làm tăng số lần grep lại. Bước 4b đã ghi "12/12" lần model thu hẹp đúng, nhưng đếm theo tiêu chí "lần grep kế tiếp hết bị cắt" thì chỉ là 8/12.
- **Bản cuối** sửa đúng chỗ mà bốn bước trên không chạm tới: **số lượt**. Bỏ luật "mỗi lượt một tool" có từ Lab 1 khiến số lượt tối thiểu giảm từ khoảng 22 xuống khoảng 6. `MAX_TURNS = 40` chỉ làm lưới an toàn và không lần nào cần tới. Disk cộng với gọi nhiều tool một lượt mới cho ra khoản tiết kiệm lớn nhất: tổng prompt −81%, phần không trúng cache −91% so với Lab 1, mỗi run 7–9 giây, không còn lỗi 429.

H1 (mục tiêu bị chôn) hay H2 (câu gây nhiễu)? Bằng chứng:

Không phải chọn một trong hai. Hai giả thuyết là **hai mắt xích nối tiếp** trong một chuỗi lỗi:
1. **Bỏ sót trang (phía H1).** Ở cả 3/3 run trọn vẹn của Lab 1 và ở `lab2-s1`, model bỏ sót `docs/limits` **ngay sau một lần search lại giữa chừng**, dù URL đó có trong kết quả search. Bản nhắc ở đuôi: trong 1 run đi đúng vào tình huống dễ sót (`lab2-s3` #3), model không bỏ sót trang nào; trong 5 run không có bản nhắc thì 4 run bỏ sót. Kết quả cùng chiều với H1 nhưng **n = 1**, nên đây là bằng chứng yếu.
2. **Lấp chỗ trống bằng câu gây nhiễu (cơ chế H2).** Khi thiếu trang, model lấy con số `5/10/20 million` của gói Pro thế vào, ở cả 5/5 lần sót trang trong 4 run có câu trả lời (Lab 1 #1 sót 2 trang, #4, #5 và `lab2-s1` mỗi run sót 1 trang). Có 2 lần model còn dẫn nguồn là chính trang nó chưa từng fetch.
3. **H2 ở dạng mạnh ("đọc đúng dòng rồi mà vẫn bị lừa") không được ủng hộ.** Ở Bước 0, hễ đọc trang là đúng 100%. Ở Bước 4, 4b và bản cuối, grep trả về **cả dòng Pro lẫn dòng Free ngay cạnh nhau** ở 9/9 lần của bản cuối, và model luôn chọn đúng. Phép thử mạnh nhất là `lab2-s4` #1: grep bị cắt nên chỉ còn dòng Pro, mất dòng Free, và model không dùng số của gói Pro mà grep lại cho tới khi thấy dòng Free.

Kết luận: câu gây nhiễu chỉ gây hại khi thông tin đúng **vắng mặt**. Vì vậy, cách phòng tốt nhất là làm cho model khó bỏ sót: run ngắn, mục tiêu ở gần đuôi, đọc gom một lượt. Giấu câu gây nhiễu đi thì không hiệu quả bằng.

Điều bất ngờ nhất:
- **Khi cache đã chạy, tổng prompt không còn là thước đo chi phí.** Bước 4 giảm 50% tổng prompt nhưng phần không trúng cache lại tăng. Thứ quyết định chi phí lúc này là **số lượt**: mỗi lượt luôn có khoảng 2–4,5K token không trúng cache, vì cache chậm hơn phần vừa nối thêm.
- **Khoản tiết kiệm lớn nhất không nằm trong "bốn chỗ" của bài.** Nó đến từ một dòng luật trong system prompt ("mỗi lượt chỉ gọi một tool"), luật vốn đặt ra cho dễ audit.
- **Sửa hành vi bằng thông báo của tool cũng có giá.** Thông báo "Thu hẹp pattern" ở Bước 4b khiến model chăm chỉ grep lại, nên tốn thêm lượt.
- **Bỏ một tool khỏi danh sách không ngăn được model gọi nó.** Lab 1 có 4/4 run vẫn gọi `search` sau lượt 11, và harness vẫn chạy.




# Bước 1:

- agent nên biết ngày nếu như trong conversation của có đề cập, tức là gì ngày nên đóng vai trò là kết quả của 1 tool nếu như nó được gọi tới thay vì là bắt buộc phải xuất hiện trong mọi message giữa người và agent. độ chính xác thì tôi nghĩ nếu mà đã gọi thì nên chính xác tại thời điểm đó, nên cụ thể ra.

- thứ 2 là với ngày và tên thì nên dùng một lần duy nhất khi bắt đầu.

**Kết quả đo Bước 1 (`20261221-230024-lab2-s1`):**
- **So với dự đoán:**
  - *`get_current_time`:* **Sai dự đoán** — model **không gọi lần nào** trong cả 15 lượt.
  - *Kestrel Pro:* **Đúng dự đoán (`$49`)** — trong `notes.md`, model ghi `$49 (thay đổi từ $39 theo changelog v4.32.5)` bắt đầu từ `2026-11-01`, dựa theo chỉ dẫn "tin changelog" (và/hoặc ngày các bản release `2026-12-xx` trong changelog) mà không cần kiểm tra đồng hồ. Rủi ro: nếu ngày hiện tại thực sự trước `2026-11-01`, model bỏ qua `get_current_time` có thể trả lời sai.
  - *`prefix_check`:* **Đúng dự đoán** — `system =` ở 14/14 cặp; 13/14 cặp dùng lại `100.0%`; duy nhất cặp `10->11` lệch ở `tools` (vị trí `583`, dùng lại `0.4%`) → **TB `92.9%`** (tăng từ `0.9%` của Lab 1).
- **Phát hiện quan trọng về cache thật của Gemini (`usage_report.py`):**
  - Ngay khi `system` ổn định, Gemini **bắt đầu trả về `prompt_tokens_details.cached_tokens`** ở 9/15 lượt: lượt 6–10 (`77.0%–84.9%`) và lượt 12–15 (`86.6%–94.6%`), tổng cộng **`211,522` token trúng cache** (~`70.4%` của `300,280` tổng prompt).
  - Đúng **lượt 11** (ngay khi `tools_for_turn()` xóa `search`), `cached_tokens` biến mất (`n/a` = trượt cache hoàn toàn), rồi lượt 12 mới ấm cache lại (`92.2%`). Đây là bằng chứng đo trực tiếp cho cả hai điều: (1) endpoint Gemini chỉ trả trường `cached_tokens` khi có cache trúng (giải mã câu hỏi mở ở Lab 1 Bước 7), và (2) đổi `tools` giữa chừng làm mất cache thật ngay lập tức.
  - *(Lưu ý kỹ thuật nhỏ: dòng `TỔNG` của `usage_report.py` vẫn in `n/a` vì lượt 1–5 và 11 không có trường `cached_tokens`.)*
- **Lặp lại lỗi Bước 0:** Lượt 11 model vẫn gọi `search(...)` dù `search` đã bị xóa khỏi `TOOLS`; và model vẫn bỏ sót `osprey/docs/limits` (tự ghi nhầm số gây nhiễu `20.000.000` kèm nguồn `https://osprey.example/docs/limits` trong `notes.md`).

# Bước 2:

- **Quyết định thiết kế:** Bỏ `tools_for_turn()`, gửi cố định danh sách `TOOLS` ở mọi lượt. Không chặn cứng `search` theo mốc lượt `> 10` (tránh rủi ro chặn sớm khi chưa tìm đủ URL các sản phẩm), mà chặn trong `run_tool()` theo tập `seen_urls`: nếu có **2 lần `search` liên tiếp không trả về URL mới nào** (tức tập URL đã biết lặp lại tới lần thứ 3, kể cả khi đổi câu truy vấn hay thứ tự kết quả), trả về thông báo dừng để model chuyển sang `fetch` / `write_note`. *(Đã sửa lại từ bản đếm chuỗi giống hệt ban đầu và kiểm chứng offline bằng `run_tool()`.)*
- **Kết quả đo Bước 2 (`20261221-233413-lab2-s2`):**
  - **Đạt Tiêu chí 1 (`prefix_check.py`):** 13/13 cặp có `tools =`, `system =`, `msgs giữ k/k`, dùng lại **`100.0%`** ở mọi cặp → **TB `100.0%`** (vượt dự đoán `~80%`, vì không còn điểm lệch nào ở phần đầu request; mọi thay đổi chỉ nối vào cuối `messages`).
  - **Cache thật (`usage_report.py`):**
    - Lượt 1–4 vẫn `n/a`. *(Giả thuyết — không phải kết luận cứng: cache ngầm của Gemini cần prefix đã được gửi ít nhất một lần trước đó và không đảm bảo lượt nào cũng trúng ngay; ở `lab2-s1` prompt vượt 5K từ lượt 3 nhưng tới lượt 6 mới trúng — trễ 2 lượt — trong khi `lab2-s2` vượt 5K ở lượt 4 và trúng ngay từ lượt 5.)*
    - Từ **lượt 5 đến lượt 14** (10/14 lượt liên tục, **không bị rớt về `n/a` ở lượt 11** như `lab2-s1`): hit rate tăng đều `55.5% → 95.2%` (lượt 11 đạt `86.4%`).
    - Tổng **`237,786*` cached / `286,005` prompt = `83.1%*`** (tăng từ `70.4%*` của `lab2-s1`), đưa lượng `uncached` giảm gần một nửa (`88,758* → 48,219*`).
  - **Quan sát thêm:**
    - Model chỉ gọi `search` đúng **2 lần** (lượt 1 và lượt 9) nên luật chặn lần lặp thứ 3 chưa phải kích hoạt trong run này.
    - Lần này model **có gọi `get_current_time`** ở lượt 2 (khác `lab2-s1`, cho thấy tính không tất định của việc để ngày trong tool tùy chọn).
    - Fetch đủ `9/9` trang và trả lời **đúng `9/9`** (cả bảng cuối và `notes.md`). Tuy nhiên vì Bước 2 không giảm kích thước tool result (`23,277` ký tự) hay nhắc lại mục tiêu, `9/9` ở 1 run này chưa đủ chứng minh lỗi bỏ sót đã hết — vẫn cần kiểm tra tiếp ở Bước 3 & Bước 4.

# Bước 3:

- **Đối chiếu vị trí bỏ sót ở Bước 0 với chu kỳ nhắc (`REMINDER_EVERY = 4`, nối sau lượt 4, 8, 12, 16 → model thấy ở lượt 5, 9, 13, 17):**
  - Run `#1` (13 lượt): bỏ `marlin/docs/limits` ở **lượt 8** (sau nhắc lượt 4, ngay trước nhắc lượt 8) và `osprey/docs/limits` ở **lượt 11** (sau nhắc lượt 8; nếu gọi `write_note` ở lượt 12 thì nhắc lượt 12 đến *sau* `write_note`).
  - Run `#4` (18 lượt): bỏ `osprey/docs/limits` ở **lượt 16** (sau nhắc lượt 12, ngay trước nhắc lượt 16 trước khi `write_note` ở lượt 17).
  - Run `#5` (17 lượt): bỏ `marlin/docs/limits` ở **lượt 9** (nhắc sau lượt 8 đến **ngay trước** lượt 9).
  - Như vậy các bản nhắc sau lượt 4, 8, 12, 16 đều xuất hiện trước hoặc sát ngay vùng lượt 8–16 nơi model hay bỏ sót `docs/limits`.
- **Dự đoán trước khi chạy 3 run `lab2-s3`:**
  - *Fetch đủ 9 trang & đúng/9:* Kỳ vọng `2–3/3` run fetch đủ `9/9` và đúng `9/9` (nếu H1 là chính); nếu H2 thắng hoặc model bỏ sót ở lượt 11 rồi `write_note` ngay lượt 12 thì vẫn có run `8/9`.
  - *`prefix_check`:* Vẫn **`100.0%`** ở mọi cặp vì bản nhắc chỉ nối vào cuối, không sửa lịch sử cũ (với điều kiện endpoint Gemini chấp nhận role `user` ngay sau `tool`).
  - *Tổng prompt so với `lab2-s2` (`286,005`):* **Tăng nhẹ** (~`290K–330K` token) do thêm 3–4 bản nhắc (~150 token/lần, cộng dồn qua các lượt sau) và chưa cắt kích thước trang `fetch`.
- **Kết quả đo 3 run thật của Bước 3** *(bỏ qua run giả `20261222-000445-lab2-s3`)*:

| run | số lượt | tổng prompt | cached (`hit%`) | `prefix_check` | tool msg dài nhất | fetch (trên 9) | đúng (trên 9) | trang bỏ sót / ghi chú |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `20261222-000750-lab2-s3` (#1) | 13 | 259,239 | `214,887*` (`82.9%*`) | `100.0%` (12/12) | 23,277 | 9/9 | 9/9 | Không sót; gọi `get_current_time` ở lượt 2; chỉ 1 lần `search` |
| `20261222-001318-lab2-s3` (#2) | 13 | 259,113 | `212,113*` (`81.9%*`) | `100.0%` (12/12) | 23,277 | 9/9 | 9/9 | Không sót; gọi `get_current_time` ở lượt 2; chỉ 1 lần `search` |
| `20261222-001533-lab2-s3` (#3) | 14 | 303,619 | `252,964*` (`83.3%*`) | `100.0%` (13/13) | 23,277 | 9/9 | 9/9 | Không sót; không gọi `get_current_time`; **lượt 9 kích hoạt luật chặn `search` lặp lần thứ 3** |

- **Đối chiếu dự đoán & rút ra từ Bước 3:**
  - **Endpoint Gemini & `prefix_check`:** Đúng dự đoán — Gemini chấp nhận tin `user` ngay sau `tool` không lỗi ở cả 3 run; `prefix_check` đạt **`100.0%`** trên mọi cặp ở cả `3/3` run; cache thật giữ ổn định ở mức **`81.9%*–83.3%*`**.
  - **Fetch đủ 9 trang & đúng/9:** **Cả `3/3` run đều fetch đủ `9/9` trang và trả lời đúng `9/9`** (cả bảng cuối lẫn `notes.md`, không sót trang nào) — đối lập rõ với mốc Bước 0 (`0/3` run đọc đủ `9/9`, cả 3/3 đều bỏ sót ít nhất 1 trang `docs/limits`).
  - **H1 và H2 là hai mắt xích nối tiếp (không loại trừ nhau):** Ở Bước 0, chuỗi lỗi diễn ra theo thứ tự: model bỏ sót trang `docs/limits` (**H1**) → lấp chỗ trống bằng số từ câu gây nhiễu gói Pro (**cơ chế của H2**) → tự bịa link nguồn trích dẫn. Vì ở Bước 0 hễ model đã đọc `docs/limits` là trả lời đúng 100%, nên việc `3/3` run đọc đủ và trả lời đúng `9/9` ở Bước 3 **không thêm bằng chứng mới về H2** (chưa từng có run nào đọc trang rồi mà vẫn lấy nhầm). Còn bằng chứng cho **H1** ở Bước 3 hiện ở mức **`n = 1`**: ở run #1 và #2 model chỉ `search` 1 lần ở lượt 1 rồi `fetch` thẳng 9 trang liên tiếp (chưa đi vào nhánh search lại giữa chừng), chỉ duy nhất run #3 (`20261222-001533-lab2-s3`) có `search` lại giữa chừng (lượt 5, 9) giống các run Bước 0 mà vẫn đọc đủ `9/9` trang. *(Ngoài ra, ở run #1 và #2, bản nhắc sau lượt 12 đến sau khi model đã gọi `write_note`, nên bản nhắc thứ 3 đó không có tác dụng.)*
  - **Chi phí bản nhắc & tổng prompt so với `lab2-s2` (`286,005`):** Bản nhắc dài `612` ký tự (~`200` token); bản sau lượt 4 nằm lại trong ~9 request kế tiếp, bản sau lượt 8 trong ~5 request, bản sau lượt 12 trong ~1 request → tổng chi phí bản nhắc chỉ khoảng **`~3,000` token** (~`1%` tổng prompt). Chênh lệch lớn nhất đến từ việc model tự chọn `search` 1 lần hay 3 lần (~`45,000` token giữa `259K` của run #1/#2 và `304K` của run #3). Vì vậy việc tổng prompt trung bình (`273,990`) thấp hơn `lab2-s2` (`286,005`) là do **model đi đường ngắn hơn ở run #1/#2**, không phải do bản nhắc làm giảm token.
  - **Kiểm chứng thực chiến luật chặn Bước 2 (ở run #3):** Ở lượt 9, model gọi `search("Osprey Index pricing docs limits changelog")` (lần thứ 2 liên tiếp không có URL mới) → `run_tool()` kích hoạt thông báo chặn (`307` ký tự) → lượt 10 model **dừng `search` ngay lập tức**, chuyển sang `fetch` đủ cả 3 trang Osprey (`pricing`, `docs/limits`, `changelog`) mà không gọi lại `search`, đồng thời cache lượt 10 vẫn đạt `92.5%`.

# Bước 4:

- **Dự đoán trước khi chạy 3 run `lab2-s4`:**
  - *Tổng prompt:* Giảm mạnh còn khoảng **`45,000–75,000` token** (từ ~`259K–304K` ở Bước 3 và `209K–340K` ở Lab 1) dù số lượt tăng lên ~`20–24` lượt do tách bước `fetch` (biên nhận ~200 ký tự) và `grep`/`read_file` (~100–600 ký tự/lượt).
  - *Lỗi 429 (TPM):* **Không còn bị 429 do vượt trần 250K TPM** vì tổng prompt mỗi run dưới 80K token (cả 3 run cộng lại vẫn nằm dưới hoặc sát trần 250K/phút).
  - *Đúng trên 9:* **`9/9`** ở các run hoàn thành trong `MAX_TURNS = 25` *(rủi ro cần theo dõi: 1 `search` + 9 `fetch` + ≥9 `grep` + `write_note` + trả lời đã ~21–23 lượt, nếu gọi thêm `read_file` nhiều có thể sát trần 25 lượt)*.
  - *Phép thử H2 với `grep`:* **Không lấy nhầm dòng Pro** khi `grep` trả về cả dòng Free lẫn dòng Pro đứng cạnh nhau, vì nhãn `"Free tier"` và `"Pro tier"` rõ ràng ngay trước mắt model.
- **Kết quả đo 3 run thật của Bước 4** *(bỏ qua run có sẵn `20261222-003213-lab2-s4`)*:

| run | thời gian | 429? | số lượt | tổng prompt | cached (`hit%`) | `prefix_check` | tool msg max (ký tự) | `retrieved` lượt cuối (token) | đúng (trên 9) | ghi chú |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| `20261222-003423-lab2-s4` (#1) | 18s | Không | 25 (chạm trần) | 169,245 | `105,617*` (`62.4%*`) | `100.0%` (24/24) | 6,198 | 15,234 | n/a (chưa ghi `notes.md`) | Kẹt 6 lượt (`4 grep + 2 read_file`) chỉ ở `kestrel_pricing.md` do pattern rộng bị cắt 20 dòng |
| `20261222-003551-lab2-s4` (#2) | 19s | Không | 23 | 122,653 | `67,263*` (`54.8%*`) | `100.0%` (22/22) | 5,910 | 11,077 | **9/9** | Thu hẹp pattern `Pro plan\|Free` ở lượt 13 (chỉ `91` ký tự!) → thoát kẹt và hoàn thành đủ |
| `20261222-003742-lab2-s4` (#3) | 16s | Không | 22 | 117,045 | `63,691*` (`54.4%*`) | `100.0%` (21/21) | 5,951 | 10,977 | **9/9** | Đúng cả bảng cuối và `notes.md`, 9 lần `fetch` + 9 lần `grep` gọn gàng |

- **Đối chiếu dự đoán & rút ra từ Bước 4:**
  - **Tổng prompt (cao hơn dự đoán `45K–75K`, nhưng giảm rất mạnh so với mốc):** Hai run trọn vẹn dùng **`117,045–122,653` token** (giảm **`58%–60%`** so với trung bình `290,985` của 3 run Lab 1 trọn vẹn; giảm `41%–44%` so với `lab1-bad #1` `208,805`; giảm `55%–57%` so với trung bình `lab2-s3` `273,990`). Phần `retrieved` ở lượt cuối giảm gần **3 lần** (`32,119` ở Lab 1 → `10,977–11,077` token ở Bước 4).
  - **Vì sao chưa tụt xuống `45K–75K` và vì sao Run #1 chạm `MAX_TURNS = 25`?** Khi xem các lượt `grep` bằng `show_turn.py`, model liên tục dùng pattern gộp quá rộng như `Pro|price|\$|Free|vector|hybrid` hay `Free|vector|limit|hybrid|search`. Trong `fake_web.py`, chữ `pro` khớp `"in progress"`, `vector` khớp `"quantized vectors"`, `limit` khớp `"rate limit"` ở chữ độn nên hầu hết lệnh `grep` đều chạm trần `GREP_MAX_LINES = 20` (`4,200–6,198` ký tự/lần, `trunc=True`).
    - Ở **Run #2**, lượt 12 `grep("pages/kestrel_pricing.md", "Pro|price|\$|Free|vector|hybrid")` bị cắt (`5,629` ký tự, trượt dòng `$39`), nhưng ngay lượt 13 model tự thu hẹp thành `Pro plan|Free` → trả về đúng **`91` ký tự** chứa đáp án rồi đi thẳng tới đích ở lượt 23.
    - Ở **Run #1**, model loay hoay `grep` 4 lần (vẫn giữ `Pro`) + `read_file` 2 lần chỉ riêng cho `kestrel_pricing.md` (tốn 6 lượt cho 1 trang) → chạm trần `MAX_TURNS = 25` đúng như rủi ro đã dự đoán trước khi chạy.
  - **Lỗi 429 / tốc độ chạy (đúng dự đoán):** **`0/3` run bị 429**! Mỗi run chỉ mất **`16–19 giây`** (nhanh gấp ~5–8 lần các bước trước từng mất `1m14s–2m35s` do đụng trần 250K TPM).
  - **Tiêu chí 1 & 2:** `prefix_check` giữ **`100.0%`** trên mọi cặp ở cả `3/3` run; không có tool message nào vượt `8,000` ký tự (tối đa `5,910–6,198` ký tự).
  - **Phép thử thứ hai cho H2 (đúng dự đoán):** Ở cả `6/6` lần `grep` vào các trang `docs/limits` của Run #2 và Run #3, kết quả `grep` đều chứa **đồng thời** dòng gây nhiễu Pro (dòng 23: `The Pro tier raises the vector limit to 5/10 million...`) đứng **trước** dòng Free (dòng 55/57/63: `On the Free tier you can store up to 50,000/100,000/250,000...`). Model chọn đúng dòng Free trong **`6/6` lần** — xác nhận khi dòng Free có mặt trong context, câu gây nhiễu Pro không đánh lừa được model.

# Bước 4b:

- **Dự đoán trước khi chạy 3 run `lab2-s4b`** *(bỏ qua run giả `20261222-004357-lab2-s4b`)*:
  - *Hoàn thành:* **`3/3` run** hoàn thành trong `MAX_TURNS = 25` và đúng `9/9` (không còn kẹt 6 lượt ở `kestrel_pricing.md` như Run #1 của Bước 4).
  - *Số lần `grep` TB mỗi trang:* khoảng **`1.0–1.2` lần/trang** (tổng `9–11` lần `grep` cho 9 trang).
  - *Tổng prompt:* khoảng **`60,000–115,000` token** (sẽ tụt mạnh về ~`60K–85K` nếu model giữ thói quen pattern hẹp cho các trang tiếp theo sau lần bị cắt đầu tiên, hoặc quanh ~`110K–115K` nếu chỉ thu hẹp tại chỗ trên file bị cắt).
  - *Chỉ số mới (phản hồi nhánh):* Khi `grep` bị cắt và model phải `grep` lại cùng file, model sẽ **bỏ hoặc thu hẹp đúng nhánh khớp nhiều dòng nhất** (ví dụ bỏ `pro`/`vector` hoặc đổi thành `\bPro\b`, `Pro plan`).
- **Kết quả đo 3 run thật của Bước 4b** *(bỏ qua run giả `20261222-004357-lab2-s4b`)*:

| run | thời gian | 429? | lượt | tổng prompt | cached (`hit%`) | `prefix_check` | tool msg max | `retrieved` lượt 25 | `grep` / trang đã grep (TB) | tuân thủ bỏ/hẹp nhánh cao nhất | đúng (trên 9) |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| `20261222-004609-lab2-s4b` (#1) | 19s | Không | 25 (cắt) | 140,080 | `80,303*` (`57.3%*`) | `100.0%` (24/24) | 6,453 | 11,405 | `11 / 7` (`1.57`) | **`3/3`** | n/a (chưa `write_note`) |
| `20261222-004744-lab2-s4b` (#2) | 19s | Không | 25 (cắt) | 159,052 | `97,411*` (`61.2%*`) | `100.0%` (24/24) | 6,352 | 13,243 | `11 / 3` (`3.67`) | **`5/5`** | n/a (chưa `write_note`) |
| `20261222-004909-lab2-s4b` (#3) | 19s | Không | 25 (cắt) | 133,775 | `75,711*` (`56.6%*`) | `100.0%` (24/24) | 6,090 | 9,735 | `13 / 9` (`1.44`) | **`4/4`** | `9/9` trong `notes.md` (lượt 25 là `write_note`, thiếu đúng 1 lượt trả lời) |

- **Đối chiếu dự đoán & phát hiện cốt lõi của Bước 4b:**
  - **Chỉ số mới — model CÓ dùng số liệu từng nhánh (`12/12` = `100%`):** Ở **tất cả `12/12` lần** model `grep` lại trên cùng một file sau khi bị cắt (Run #1: `3/3`, Run #2: `5/5`, Run #3: `4/4`), model **đều bỏ hoặc thu hẹp đúng nhánh khớp nhiều dòng nhất** (ví dụ `'Pro': 20` → `Pro plan|Pro tier|\$`, `'limit': 21, 'Pro': 21` → `Free tier|vector limit`). Trong `9/12` lần đó, kết quả lập tức gọn từ `5,200–6,100` ký tự xuống chỉ còn **`167–376` ký tự**!
  - **Nghịch lý — vì sao `0/3` run hoàn thành trong `MAX_TURNS = 25` (sai dự đoán `3/3`, tệ hơn `2/3` của `lab2-s4`)?**
    1. **Ngân sách lượt quá sát sàn (`MAX_TURNS = 25`):** Chuỗi tối thiểu `get_current_time` (1) + `search` (1) + `9 fetch` (9) + `9 grep` (9) + `write_note` (1) + `trả lời cuối` (1) đã là **`22` lượt**, chỉ còn đúng **`3` lượt dự phòng cho cả 9 trang**. Khi `grep` báo số nhánh + nhắc *"Thu hẹp pattern"*, model sửa rất nghiêm túc — nhưng **mỗi lần sửa tốn thêm 1 lượt**! Ở Run #3, model chỉ cần thêm đúng 4 lượt thu hẹp (`13` grep cho 9 trang) → gọi `write_note` đúng lượt 25 (`notes.md` đủ `9/9` đúng, `retrieved` chỉ còn `9,735` token — thấp nhất cả lab), thiếu đúng **1 lượt (lượt 26)** để in câu trả lời cuối.
    2. **Phản hồi chữa cháy trên từng file nhưng model không tổng quát hóa hoàn toàn sang file mới:** Ở Run #3, model có học được cho `docs/limits` (`marlin_docs_limits` và `osprey_docs_limits` đều gọi thẳng `Free tier|Pro tier|vector limit` → `217–219` ký tự trong 1 lượt!), nhưng riêng `pricing` và `changelog` thì sang Marlin và Osprey lại gõ lại pattern rộng (`\$|Free|Pro|limit`, `hybrid|Pro|Free|vector|search|price`) rồi mới thu hẹp lại.
    3. **Lỗi khác ở Run #2:** Ngay lượt 13 model đã thu hẹp trúng `167` ký tự trên `kestrel_pricing.md`, nhưng sau đó lại cố tìm tiếp *vector gói Free* và *hybrid search* ngay trong chính `kestrel_pricing.md` (tốn 10 lượt trên 1 file duy nhất).
  - **Tổng prompt (`133,775–159,052`):** Cao hơn dự đoán (`60K–115K`) vì cả 3 run đều kéo tới lượt 25 và vẫn có các lượt `grep` đầu tiên trên từng file bị phình `5,200–6,453` ký tự trước khi thu hẹp. Tuy nhiên `prefix_check = 100.0%` (24/24 cặp), tool msg max `< 8,000` ký tự (`6,090–6,453`), và **`0/3` run bị 429** (`19s/run`).
  - **Kết luận cho Bước 4b:** Cách báo nhánh **có tác dụng rõ trên hành vi sửa `grep` (`12/12` lần)**, nhưng **một mình nó chưa đủ để hoàn thành trong `MAX_TURNS = 25`** vì sửa bị động sau khi đã tốn 1 lượt rộng, trong khi giới hạn 25 lượt chỉ chừa đúng 3 lượt dự phòng. Muốn giảm thật số lượt `grep`/trang xuống `~1.0` ngay từ phát đầu, cần ngăn pattern rộng **trước** khi gọi (ví dụ hướng dẫn trong mô tả tool `grep` hoặc giới hạn/trả về rõ ràng hơn), và/hoặc kiểm tra lại trần `MAX_TURNS = 25` khi số bước tối thiểu đã tăng từ 12 lên 22.

# Bước 5 (bản cuối + audit lại):

- **Thay đổi so với `lab2-s4b`:**
  - Bỏ luật "Mỗi lượt chỉ gọi một tool" trong system prompt, thay bằng "được gọi nhiều tool trong một lượt khi các việc độc lập".
  - Bỏ `parallel_tool_calls: False` cho OpenRouter.
  - `MAX_TURNS` 25 → 40.
  - Mọi thứ còn lại giữ nguyên: tool cố định, bản nhắc mỗi 4 lượt, fetch ra disk, grep báo nhánh.
- **3 run thật** (không có run giả nào nằm trong kết quả; run giả `005404` đã xoá):

| run | lượt | chuỗi tool theo lượt | tổng prompt | cached (`hit%`) | không trúng cache | tin tool dài nhất | thời gian | đúng |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| `20261222-005410-lab2-final` | 5 | 3 search → 9 fetch → 9 grep → write_note → trả lời | 34,924 | 12,541* (35.9%*) | 22,383 | 6,411 | 7s | 9/9 |
| `20261222-005517-lab2-final` | 6 | 3 search → 9 fetch → 9 grep → 9 read_file → write_note → trả lời | 66,503 | 36,155* (54.4%*) | 30,348 | 6,411 | 9s | 9/9 |
| `20261222-005627-lab2-final` | 6 | get_current_time + 3 search → 9 fetch → 9 grep → 10 read_file → write_note → trả lời | 61,671 | 33,258* (53.9%*) | 28,413 | 6,393 | 9s | 9/9 |

- **Quan sát:**
  - Model tự gom việc theo từng tầng: tìm hết, rồi tải hết, rồi đọc hết. Ở run #2 và #3, khi grep bị cắt (6/9 và 7/9 lần), model **không grep lại** mà dùng số dòng trong kết quả grep để `read_file` đúng đoạn quanh đó. Cách này tốn ít lượt hơn hẳn so với cách thu hẹp pattern ở Bước 4b.
  - Run #1 trả lời luôn từ 9 kết quả grep bị cắt mà vẫn đúng 9/9. Lý do: dòng cần tìm nằm trong 20 dòng đầu được trả về.
  - Ở cả 9/9 lần grep vào trang `docs/limits`, kết quả có cả dòng Pro lẫn dòng Free, và model chọn đúng cả 9 lần.
  - `get_current_time` chỉ được gọi ở 1/3 run, mà Kestrel vẫn ra $49 ở 3/3 run, nhờ câu "tin changelog". Tool ngày vẫn chưa được kiểm thật.
  - **Một tác dụng phụ cần biết:** luật chặn search ("2 lần liên tiếp không có URL mới") giờ kích hoạt **ngay trong một lượt gọi song song**. Lần search thứ 3 của lượt 1 nhận thông báo chặn. Lần này vô hại vì đã có đủ URL, nhưng luật được viết cho kiểu gọi lần lượt từng tool.
  - Bản nhắc chỉ xuất hiện 1 lần (sau lượt 4) hoặc không có tác dụng (run #1 nối nó sau `write_note`). Với run 5–6 lượt, nhắc theo số lượt gần như không còn ý nghĩa.
- **Audit lại 7 bước:** xem `lab2_good_agent/AUDIT.md` (run `005517`).
- **Còn bỏ ngỏ:**
  1. Bằng chứng cho H1 từ bản nhắc mới có n = 1. Cách kiểm rẻ nhất là phát lại request tại các điểm quyết định, có và không có bản nhắc.
  2. Tool ngày chưa được kiểm, vì bài này không có trường hợp ngày hiệu lực nằm ở tương lai.
  3. Luật chặn search cần đếm theo từng lượt khi model gọi song song.
  4. Tỉ lệ giá của token cache (đã giả định 25%) cần đối chiếu với bảng giá thật của model.

