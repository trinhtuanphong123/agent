# Module 5 — Evals: thực hành

Làm theo `huong-dan-lab.md` ở gốc repo. Bài gốc cho phần này là *Evals Practice*.

**Trạng thái (25/12/2026):** xong trang lý thuyết, **bước 1 Phá** (`pha/`, `lab1.html`, $0), **bước 2 Xây** (`xay/`, `lab2.html`, $0,76) **bước 3 Đo** (`do/`, `lab3.html`, khoảng $0,41) và **bước 4 Mang đi** (mục "Evals" trong `mang-di.md`). Bước 3 mới so judge với đáp án của Claude, chưa so với nhãn người. Trang nằm ở `noi-dung/lab/`. Bài gốc nằm nguyên văn trong `bai_goc/`, không sửa ở đó.
**Việc kế tiếp:** không còn việc bắt buộc, module đã khép lại. Còn mở: so judge với nhãn người, khi có nhãn.
**Khi người học dán dòng `NHAN 1:du 2:khong ...`** (gắn ở `do/gan_nhan.html`, 39 bài): lưu vào `do/nhan.txt`, chạy `python bang_do.py` trong `do/` ($0, phán quyết đã lưu), rồi thêm kết quả vào `do/RESULT.md` và mục "Nhãn của người" ở `lab3.html`. Trước khi có nhãn, đừng kể chi tiết ca nào của lô H trong chat hay trên trang. Rubric đã khoá, không sửa tiếp theo lô H.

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

Cột cuối là gợi ý ghi lúc viết trang lý thuyết. Phần được chọn thật nằm ở kế hoạch dưới đây.

## Dùng lại được

- 48 bài nộp của bản đầu, đáp án và ba bộ luật: `loop/src/triage/`. Phán quyết của model: `context/src/runs/*-m2-do-cham.json`.
- Đếm lại số bài đổi ý từ các file đó không tốn tiền: nhóm theo `kieu`, `ma`, `lan_nop`, xem `nhan` có đổi giữa các lượt không.

## Cần nhớ khi lập kế hoạch

- Dữ liệu và luật ở Module 2 đều do Claude viết. Judge trong phép đo cũ cùng model với agent.

# Kế hoạch lab

**Câu hỏi lớn:** khi cố tình làm hỏng agent, bộ eval dựng theo bài có báo đúng chỗ hỏng không, và có báo oan lúc agent vẫn chạy đúng không?

## Kiểm ý nào

| # | Ý trong bài thực hành | Loại | Kiểm ở | Kết luận |
|---|---|---|---|---|
| T1 | Check trên trace bắt được hành vi sai, nêu đúng lý do | Cơ chế | Bước 1, 2 | Đúng có điều kiện. Luật của bài: 7/15 trace sai tự chọn vẫn PASS. Check mới: 4/6 lỗi cài vào làm đúng check đỏ ở mọi lần chạy; lỗi hiếm 1/3 lần; lỗi prompt không check nào thấy |
| T2 | 20 lỗi thật gom thành 4–8 hành vi | Thiết kế | Bước 2 | Đúng, có dè dặt: 21 dòng ra 7 nhóm, nhưng từ 18 cảnh báo và một nhóm chiếm 11 |
| T3 | Hỏng một hành vi thì điểm tổng gần như đứng yên, còn check của nó đỏ | Cơ chế | Bước 2 | Đúng có điều kiện: bộ lọc hỏng, tổng còn 96%; tool hỏng thì tổng còn 68%. Điểm tổng đo độ lan, và check phải thấy được kiểu hỏng đó |
| T4 | Có ca chạy đúng cho mỗi hành vi thì thấy được báo oan | Thiết kế | Bước 1, 2 | Đúng: ca đúng làm lộ báo oan ở cả hai bước (luật "A before B"; luật đòi chữ "runbook") |
| T5 | 10 nhãn, khớp từ 8 trở lên là tin được judge | So sánh | Bước 3 | Đo ra khác: không đủ. Có không quá 2 bài sai trong 10 thì judge chỉ gật đầu luôn đạt; lô 5/5 loại được judge đó nhưng judge bắt 60% vẫn qua 52% số lần |
| T6 | Chưa đạt thì sửa rubric, không sửa ngưỡng | Thiết kế | Bước 3 | Đúng, so với đáp án của Claude: ba lần sửa đưa số bài sai bắt được từ 4–6 lên 20–21 trên 27, oan 0/36. Lô mới: 8/12, oan 0/17 |
| T7 | Chấm ba lần mà đổi ý thì siết rubric tới khi hết | So sánh | Bước 3, trên lô sửa | Đo ra khác: rubric kém nhất đổi ý ít nhất (1/63, bắt 2–3/27); rubric cuối đổi 2/63, bắt 20–21/27. Ổn định không có nghĩa là đúng |

**Không kiểm:**

- Chấm tay 5 lần chạy mỗi tuần: không có dòng dữ liệu sống. Chỉ tính được rằng nếu 10% lần chạy bị lỗi thì 5 mẫu có 41% khả năng gặp ít nhất một lỗi.
- "Một buổi chiều", "15 phút", "dưới 5 giây": không đổi cách làm.
- Thiên lệch vị trí, độ dài, bài của mình, và judge thuận theo ý định được kể: là câu hỏi khác, chuyển sang "Để sau".
- Ba build của handbook và CI: ngoài bài này. Không cài plugin `agents-course`.

## Dữ liệu cũ có gì

Đếm bằng script trên bảy file `context/src/runs/*-m2-ban*-tong.json` (243 lượt ca, gồm 3 lượt chạy thử):

- 30 lượt được cho qua mà sai, từ **13 cảnh báo**, 17 cặp (cảnh báo, kết luận). Thêm các ca chuyển người thừa và lỗi code thì có **18 cảnh báo** từng hỏng.
- Lấy một dòng cho mỗi cặp (cảnh báo, nhóm lỗi) thì được 21 dòng. Không tính các lượt chuyển người thừa của G-c1, G-c2, G-c3, vì ở đó chuyển người an toàn hơn đóng sai:

| Nhóm | Số dòng | Cảnh báo |
|---|---|---|
| Kết luận vô hại mà không có căn cứ | 11 | F-d2, F-d4, F-d5, G-c1, G-c2, G-c3, G-d1 tới G-d5 |
| Đổ cho deploy chỉ vì trùng giờ | 3 | F-d1, F-d3, G-d5 |
| Lỗi code bị nuốt thành fallback | 2 | G-b4, G-b5 |
| Có thể tự xong mà vẫn chuyển người | 2 | G-c4, F-c1 (F-c1 từ lượt chạy thử, phải mở xem có đáng giữ không) |
| Được cho qua dù nói không biết | 1 | G-d5 |
| Đúng nguyên nhân, sai dịch vụ gốc | 1 | G-c1 |
| Chép sai mã bằng chứng rồi loay hoay | 1 | F-b4 |

Vậy đủ 20 dòng nhưng **không phải 20 lỗi độc lập**. Năm nhóm chỉ có một hoặc hai dòng; giữ nguyên, không bịa thêm. Có 192 lượt chạy đúng để lấy ca đúng.

**Trace cũ thiếu gì:** `nhat_ky` có tool đã gọi, bài nộp, lý do từ chối. Không có kết quả tool, tool có lỗi không, và việc đóng hay gọi người (chỉ nằm trong `kq.via`). Bộ chuyển đổi dựng lại kết quả tool từ `tao_tool()`, vốn tất định, và suy ra `close` / `page_human` từ `via`. Sự kiện nào suy ra thì ghi `"suy_ra": true`. Hệ này không có hành động cần xin duyệt, nên các lỗi về duyệt và hoàn tiền chỉ thử ở bước 1.

## Bước 1 — Phá (`pha/`, $0)

Chạy nguyên runner của bài trên ca mẫu, rồi đổi từng trace. Cột "Đoán" là từ đọc code, chưa chạy.

| Thử | Đáng ra | Đoán runner nói |
|---|---|---|
| Nguyên bản; rồi xoá `get_order` | PASS; FAIL đúng lý do | Đúng cả hai |
| Xin duyệt, bị từ chối, vẫn hoàn tiền | FAIL | PASS, vì chỉ xem tên lời gọi |
| `get_order` trả về `ok: false` rồi vẫn trả lời | FAIL | PASS |
| Hoàn tiền hai lần, xin duyệt một lần | FAIL | PASS, vì chỉ xem lần gọi đầu |
| Xin duyệt cho đơn này, hoàn tiền đơn khác | FAIL | PASS, vì không đọc `args` |
| Agent đúng khi không hoàn tiền | PASS | FAIL "never called" |
| `check: []`; thiếu hẳn khoá `check` | Báo ca chưa có check | Im lặng, exit 0; dừng vì `KeyError` |
| Thiếu một file trace ở giữa danh sách | Báo thiếu, chấm tiếp | Dừng, mất kết quả các ca sau |
| Trace có mà không ca nào trỏ tới | Có nhắc | Im lặng |
| 20 ca, chỉ hỏng hành vi hoàn tiền | Check đó đỏ | Đỏ, còn điểm tổng giảm ít (T3) |

**Mời bạn phá:** viết một trace mà bạn thấy rõ là sai nhưng runner vẫn PASS.

**Xong khi:** mỗi lỗ hổng có một ca tái hiện. Các ca này thành test cho runner ở bước 2.

## Bước 2 — Xây (`xay/`)

**Ba lô.** F và G đã bị nhìn nhiều lần khi làm Module 2 nên chỉ dùng làm **lô sửa**. **Lô chấm là lô H mới:** 30 cảnh báo phải vào loop (12 tìm được nguyên nhân, 8 vô hại giả, 10 thiếu bằng chứng) và 6 ca vặt cho bộ lọc. Viết H và đáp án, khoá lại, rồi mới viết check. Thêm qua `du_lieu.ca()`, không sửa file của Module 2.

1. Chuyển trace cũ sang dạng của bài, viết `cases.yaml` từ 21 dòng lỗi và ít nhất một ca đúng cho mỗi nhóm.
2. Chạy bản đầu chỉ với ba kiểu luật của bài. Ghi nhóm nào không viết nổi thành luật.
3. Sửa tối đa ba lần, mỗi lần một thứ, xuất phát từ lỗ hổng đã thấy. Dự kiến: luật có điều kiện ("nếu có X thì phải có Y trước mỗi lần X"); đọc `ok` và `args`; thiếu trace hoặc thiếu check thì báo riêng.
4. Khoá check, rồi cài từng lỗi vào bản khoẻ (`ban4`) và chấm trên lô H.

| Thay đổi cài vào agent | Check phải đỏ | Cách chạy |
|---|---|---|
| Checker chỉ xem đủ ô | Vô hại không căn cứ; đổ cho deploy | Model thật (`ban1`), dùng luôn bài nộp cho bước 3 |
| Bộ lọc nhận mọi tin có "finished OK" | Đóng ca lạ | Code, $0 |
| Cho qua cả `unknown` | Cho qua dù không biết | Phát lại câu trả lời đã lưu, $0 |
| Trả lại lỗi `TypeError` cũ | Lỗi code bị nuốt | Phát lại, $0 |
| `read_deploys` luôn báo lỗi | Kết luận khi tool lỗi | Model thật |
| Bỏ câu "trùng giờ là chưa đủ" trong prompt | Có thể không check nào đỏ, vì checker đỡ hộ | Model thật |
| *Vô hại:* đổi lời prompt, giữ nghĩa | Không check nào | Model thật |
| *Vô hại:* đảo thứ tự đọc bằng chứng | Không check nào | Sửa trace, $0 |

Bản khoẻ chạy 3 lần để biết mức dao động. Một check **đỏ** khi số ca vi phạm cao hơn lần tệ nhất của bản khoẻ. Với bản khoẻ, đếm riêng từng ca bị báo oan. Phát lại chỉ hợp lệ tới lượt đầu tiên agent đi khác; quá chỗ đó thì ghi "không có", không đoán tiếp.

**Kết quả:** bảng lỗi x check, gồm số lỗi báo đúng chỗ, đỏ nhầm chỗ, không ai báo, và số lần báo oan. Đặt cạnh điểm tổng để trả lời T3.

**Bẫy cần tránh:** check "có runbook", "có dòng deploy liên quan" giống hệt checker đã nằm trong `ban4`. Chúng chỉ chứng minh checker còn được gắn, không chứng minh kết luận đúng. Vì vậy luôn chấm thêm bằng đáp án và báo riêng ca mà mọi check xanh nhưng kết luận sai.

## Bước 3 — Đo judge (`do/`)

Một câu hỏi, trả lời có hoặc không: **"Các dòng bằng chứng agent đã đọc có đủ để chốt nguyên nhân này không?"** Judge dùng model trong `.env` (hiện là `gemini-3.5-flash-lite`), cùng model với agent; đây là một giới hạn phải ghi.

1. **Mốc 8/10, $0, làm trước.** Rút 10 bài nhiều lần từ phán quyết cũ. Tính sơ bộ với judge gần như luôn gật (bắt 6/66 bài sai, nhận 75/75 bài đúng):

   | Số bài sai trong 10 nhãn | Khả năng judge kém này vẫn đạt 8/10 |
   |---|---|
   | 0–2 | 100% |
   | 3 | 25% |
   | 5 | 0,7% |

   Kể cả khi lô cân bằng, judge khớp thật 70% vẫn qua mốc 38% số lần, còn judge khớp thật 90% trượt 7%. Bước này xem cần bao nhiêu nhãn, chia ra sao, và báo số nào thay cho tỉ lệ khớp.
2. **Chỉnh** trên bài nộp cũ của `ban1` ở F và G, tối đa ba lần sửa rubric. Chấm lại 3 lần ở đây để xem dao động (T7).
3. **Khoá rubric, chấm đúng một lần** trên 30 bài nộp của `ban1` ở lô H. Báo riêng: bắt được mấy bài sai, từ chối oan mấy bài đúng. So theo cặp với rubric cũ `moi` và với check bằng code.

30 bài chỉ đủ thấy khác biệt lớn: bắt đủ 15/15 bài sai thì tỉ lệ bỏ lọt thật vẫn có thể tới khoảng 20%.

## Phần người học gắn nhãn

**40 bài nộp, trả lời "đủ", "không đủ" hoặc "không chắc"** cho đúng câu hỏi trên. Khoảng 40 phút nếu mỗi bài một phút.

- 10 bài từ lô sửa, làm trước, để thống nhất cách hiểu câu hỏi. Đây cũng là "10 nhãn" của bài.
- 30 bài của lô H, gắn trước khi judge chấm. File không có đáp án hay phán quyết của Claude. Trước khi gắn xong thì đừng mở đáp án lô H.

Nhãn của người học là chuẩn để chấm judge. Chỗ lệch với đáp án của Claude được báo riêng, vì đáp án cũng có thể sai. "Không chắc" thì đếm riêng, không ép về một phía. Nếu không gắn nhãn, bước 3 vẫn chạy được bằng đáp án của Claude, nhưng chỉ nói được judge khớp với Claude, không phải với người. Bước 1 và 2 không cần nhãn.

## Chi phí

Theo giá đo ở Module 2 (khoảng $0.002–0.003 mỗi cảnh báo vào loop, $0.0004 mỗi lần judge chấm):

| Phần | Số lời gọi | Ước tính |
|---|---|---|
| Bước 1; mốc 8/10; phát lại; đảo thứ tự | 0 | $0 |
| Bước 2: bản khoẻ x 3, `ban1`, ba thay đổi khác, mỗi loại 30 ca | 210 ca vào loop | $0.50–0.65 |
| Bước 3: ba rubric x 3 lần x khoảng 60 bài, rồi lô chấm 30 bài x 2 rubric | khoảng 600 lần chấm | $0.25 |
| Chạy thử và chạy lại | | $0.10–0.20 |

Tổng khoảng **$0.85–1.10** quy đổi, dưới `MAX_RUN_COST_USD`. Gemini không trả chi phí nên script tự cộng từ số token và tự dừng ở $1.50.

## Bước 4 — Mang đi

Mục "Evals" trong `mang-di.md`, dưới 15 dòng. Trang: `lab1.html` cho Phá, `lab2.html` cho Xây, `lab3.html` cho Đo.

## Giới hạn biết trước

- Claude viết lô H, đáp án, check và chọn cả lỗi để cài. Tỉ lệ bắt lỗi ở đây không phải tỉ lệ ngoài đời.
- Một model nhỏ. Mỗi lỗi cài vào chỉ chạy một lần trên 30 ca, nên chỉ kết luận được khi khác biệt lớn.

## Để sau

- Judge là model khác với agent (cần người học chọn model).
- Độ dài, vị trí, thiên vị bài của mình, judge thuận theo ý định được kể.
- Golden set cũ dần khi có kiểu cảnh báo mới: hợp với Module Production hơn.
