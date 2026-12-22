# Lab 3 — Kết quả

Model: `gemini-3.5-flash-lite` (Gemini trực tiếp, Free Tier). Ghi dự đoán **trước** khi chạy.

## Thí nghiệm 1 — needle

### Dự đoán

- Q1 (bước 1a, `0.5` và `last` có đúng không): Dự đoán **cả hai đều `đúng`** (1/1) vì log ~30K token chưa quá dài và bước 1a chưa có fact nhiễu, model hiện đại thường kéo phẳng tốt đường cong chữ U cho bài toán tìm 1 mã đơn lẻ.
- Q2 (fact nhiễu làm hỏng vị trí nào, theo kiểu nào): Fact nhiễu sẽ làm hỏng vị trí **`0.5`** nhiều hơn **`last`** (vì ở `last`, fact thật đứng ngay sát câu hỏi ở tin cuối). Kiểu hỏng chính: **`nhầm nhiễu`** (lấy nhầm mã của staging/vault/Herald) hoặc `lẫn nhiễu`, ít khi trả `không thấy`.
- Q3 (nếu không thấy hiệu ứng thì kết luận gì): Chỉ kết luận được rằng trên bài toán tìm 1 mã đơn lẻ ở ~30K token, `gemini-3.5-flash-lite` xử lý tốt cả vị trí giữa — chưa chứng minh đường cong chữ U biến mất ở context dài hơn hay tác vụ nhiều bước. **Không mâu thuẫn** với việc nhắc mục tiêu ở Lab 2, vì Lab 2 là duy trì kế hoạch nhiều bước (9 trang × 3 sản phẩm) qua 13–18 lượt, không chỉ tra 1 dòng duy nhất, và chi phí nhắc chỉ ~1% token.

### Kết quả

| Bước | Run | Vị trí | Đúng / số lần | Kiểu sai | prompt (token) |
|---|---|---|---|---|---|
| 1a | `20261222-191002-lab3-needle-d0` | 0.5 | 1/1 | — (`7341-KQ`) | 51,883 (`cached: -`) |
| 1a | `20261222-191002-lab3-needle-d0` | last | 1/1 | — (`7341-KQ`) | 51,895 (`cached: 2,657`) |
| 1b | `20261222-191520-lab3-needle-d4` | 0.5 | **0/3** | nhầm nhiễu ×3 (`1734-QK`, mã *vault* của Heron, fact nhiễu ở 0.4) | 52,026 |
| 1b | `20261222-191520-lab3-needle-d4` | last | 2/3 | nhầm nhiễu ×1 (`1734-QK`) | 52,038 |
| 1b' đối chứng | `20261222-191637-lab3-needle-d4` | 0 | 3/3 | — | 52,026 |
| 1b' đối chứng | `20261222-191637-lab3-needle-d4` | 1 (cuối log, vẫn trong lịch sử) | 2/3 | nhầm nhiễu ×1 (`7341-QK`, mã của Herald, fact nhiễu ở 0.9) | 52,026 |

Bước 1b' (`--positions 0,1`) không có trong PLAN: Claude thêm vào để tách hai khả năng (xem bên dưới). Bước 1c không chạy.

### So với dự đoán

- **Q1 (đúng dự đoán):** Ở bước 1a (chưa có fact nhiễu), cả `0.5` và `last` đều trả lời **`đúng`** (`7341-KQ`).
- **Điểm bất ngờ nhỏ về kích thước:** Script ước lượng ~30K token (theo 4 ký tự/token), nhưng `prompt_tokens` thật lên tới **`51,883–51,895`** token (~1.7× ước tính, vì log chat nhiều mốc `[Day xx HH:MM]` và tên ngắn tốn nhiều token hơn văn xuôi).
- **Q2 (đúng hướng, sai mức độ):** có 4 fact nhiễu thì vị trí `0.5` hỏng **3/3**, `last` hỏng 1/3. Kiểu hỏng đúng như đoán: luôn là `nhầm nhiễu`, không lần nào `không thấy` hay `lẫn nhiễu`. Cả 4 lần sai đều chọn fact nhiễu **cùng tên dự án** (`Project Heron`, khác loại mã) hoặc **gần như cùng tên** (`Herald`, mã chỉ đảo chữ). Hai fact nhiễu khác dự án rõ ràng (Heather, bản staging) chưa lần nào bị chọn.
- **Đường cong theo vị trí (gộp 1b + 1b'):** `0` → 3/3, `0.5` → 0/3, `1` → 2/3, `last` → 2/3. Hình dạng khớp chữ U: đầu tốt nhất, giữa tệ nhất.
- **Hai điều làm kết luận yếu đi:**
  - Mỗi vị trí chỉ n=3, và ba lần lặp gửi **cùng một request** (lần 2–3 đọc cache ~50K token), nên chúng chỉ khác nhau ở phần lấy mẫu của model, không phải ba phép thử độc lập.
  - Vị trí bị trộn với khoảng cách tới fact nhiễu. Ở `0.5`, fact nhiễu mạnh nhất (`1734-QK`) nằm ở 0.4, ngay sát. Ở `1`, lần sai chọn đúng fact nhiễu ở 0.9. Ở `0`, fact nhiễu gần nhất ở 0.15 và không lần nào sai. Từ số liệu này chưa tách được "nằm giữa nên bị lu mờ" với "có fact giống nằm sát bên". Muốn tách: đặt fact thật ở 0.5 và dời fact nhiễu ra xa (sửa `DISTRACTOR_AT`), hoặc chạy 1c.
- **Q3 không cần dùng tới**, vì đã thấy hiệu ứng. Nhưng ý trong Q3 vẫn đúng: 1a (không có fact nhiễu) cho thấy tìm một mã duy nhất ở 52K token là dễ. Cái làm model hỏng là **fact gần giống**, giống tình huống H2 ở Lab 1–2 (số của gói Pro bị lấy thay cho gói Free).



## Thí nghiệm 2 — cache_probe

### Dự đoán

- Q4 (`cached` ở lần 2 của từng biến thể):
  - same: Gần hết (~`7,000–8,000` token, `hit% ~90–99%`) vì giống hệt 100% từ byte đầu.
  - ts_start: `0` (`-`) vì timestamp đổi ở ngay byte đầu của `system`, phá toàn bộ prefix.
  - ts_end: Gần hết phần sổ tay (~`7,000–8,000` token) nếu cache khớp theo token prefix; hoặc `0` (`-`) nếu cache băm theo ranh giới message `system`.
  - ts_user: Gần hết (~`7,000–8,000` token) vì toàn bộ `system` giữ nguyên hoàn toàn, timestamp nằm ở tin `user` cuối.
- Q5 (ts_end khác ts_user thế nào): Nếu Gemini cache theo chuỗi token thuần túy thì `ts_end` và `ts_user` gần như tương đương (đều giữ trọn ~7–8K token sổ tay ở đầu, chỉ lệch vài token ranh giới `system`/`user`). Nếu cache phụ thuộc ranh giới message/role thì `ts_end` sẽ mất cache của cả khối `system` còn `ts_user` vẫn giữ nguyên. Ngoài ra `ts_user` dùng chung được prefix `system` với biến thể `same`.
- Q6 (prefix ~600 token có được cache không, ngưỡng của Gemini): Dự đoán **không được cache** (`-`) vì quá ngắn; ngưỡng tối thiểu của implicit cache trên Gemini đoán khoảng **`1,024–2,048` token** (hoặc ~`2K–4K` token theo gợi ý từ Lab 2, lưu ý cache ngầm không đảm bảo trúng ở mọi lượt).

### Kết quả

| Bước | Run | Biến thể | Lần | prompt | cached | hit% |
|---|---|---|---|---|---|---|
| 2a | `20261222-191020-lab3-cache-8000` | same | 1 | 8,663 | - | 0% |
| 2a | `20261222-191020-lab3-cache-8000` | same | 2 | 8,663 | 6,616 | 76% |
| 2a | `20261222-191020-lab3-cache-8000` | ts_start | 1 | 8,694 | - | 0% |
| 2a | `20261222-191020-lab3-cache-8000` | ts_start | 2 | 8,694 | - | 0% |
| 2a | `20261222-191020-lab3-cache-8000` | ts_end | 1 | 8,693 | - | 0% |
| 2a | `20261222-191020-lab3-cache-8000` | ts_end | 2 | 8,693 | - | 0% |
| 2a | `20261222-191020-lab3-cache-8000` | ts_user | 1 | 8,694 | - | 0% |
| 2a | `20261222-191020-lab3-cache-8000` | ts_user | 2 | 8,694 | - | 0% |

`prefix_check.py` (bước 2b), ký tự khác nhau đầu tiên của từng biến thể (run `20261222-191020-lab3-cache-8000`, sổ tay `28,832` ký tự):
- `same` (`1->2`): vị trí lệch `28,967` (`cuối request`, dùng lại `100.0%`, `system =`)
- `ts_start` (`3->4`): vị trí lệch **`31`** (`system`, dùng lại `0.1%`, `system ĐỔI` ngay ở phần giây/micro giây đầu system)
- `ts_end` (`5->6`): vị trí lệch **`28,865`** (`system`, dùng lại `99.5%`, `system ĐỔI` sau toàn bộ sổ tay)
- `ts_user` (`7->8`): vị trí lệch **`28,884`** (`messages[1]`, dùng lại `99.6%`, `system =`)

Chạy thêm (Claude, sau khi bạn ghi phần trên):

| Bước | Run | Biến thể | Số lần trúng | cached (khi trúng) |
|---|---|---|---|---|
| 2d | `20261222-191756-lab3-cache-8000` (`--repeat 3 --gap 10`) | same | **3/3** (kể cả lần 1: cache từ run 2a, ~7 phút trước, vẫn còn) | 6,616–6,621 / 8,663 |
| 2d | nt | ts_user | **0/3** | — |
| 2d | nt | ts_end | **0/3** (kể cả giữa các lần lặp của chính nó) | — |
| 2d | nt | ts_start | 0/3 | — |
| 2c | `20261222-191957-lab3-cache-600` | same, prefix 699 token | 0/3 | — |
| 2e | `20261222-192057-lab3-cache-8000` | same | 3/3 | 6,616–6,621 / 8,663 |
| 2e | nt | **ts_tail** (system + tin user đầu giữ nguyên, dấu thời gian ở một tin user **thứ hai**) | **3/3** | 6,615–6,665 / 8,705 |

Bước 2e không có trong PLAN: Claude thêm biến thể `ts_tail` vào `cache_probe.py` để kiểm giả thuyết dưới đây.

### So với dự đoán

- **`same` và `ts_start` (đúng dự đoán Q4):** `same` lần 2 trúng cache **`6,616 / 8,663` (`76%`)**; `ts_start` lần 2 trượt hoàn toàn (`-`, `0%`) khớp với việc `prefix_check` báo lệch ngay ký tự `31`.
- **`ts_end` và `ts_user` (lệch dự đoán Q4/Q5 — cần lưu ý):** Cả hai đều ra **`-` (`0%`)** ở lần 2, dù `prefix_check` cho thấy phần đầu sổ tay giữ nguyên `99.5%–99.6%` (`28,865–28,884` ký tự). Chưa đủ cơ sở để kết luận `ts_user` hay `ts_end` không cache được (giả thuyết: do cache ngầm của Gemini không đảm bảo trúng ở mọi lần lặp, nhất là khi chỉ gửi `--repeat 2` cách nhau `3s`, hoặc có ranh giới cache ~2K token như thấy ở `same` chỉ trúng `6,616` thay vì `~8,600`). Cần chạy thêm với `--repeat` lớn hơn / `--gap` lớn hơn (và bước `2c` cho Q6) nếu muốn phân xử chắc giữa `ts_end` và `ts_user`.
- **Sau khi chạy thêm (2c, 2d, 2e):** giả thuyết "cache ngầm không đảm bảo" **không giải thích được** số liệu. `same` trúng 7/8 lần (lần trượt duy nhất là request đầu tiên của cả lab), trong khi `ts_user` trượt **5/5** và `ts_end` trượt **5/5**, dù phần đầu giống nhau 99.5% (`ts_user` còn có system giống hệt `same` từng byte). Còn `ts_tail` trúng 3/3.
- **Giả thuyết hiện tại (khớp mọi số đo của Lab 2 và Lab 3, nhưng chưa có tài liệu nào xác nhận):** cache ngầm của Gemini **không dùng riêng system làm prefix**. Nó khớp theo chuỗi tin nhắn: system phải giống hệt, rồi tính tiếp từ đầu chuỗi tin nhắn. Tin nhắn đầu tiên khác thì trượt, dù system giống từng byte (`ts_user`). Đổi cuối system cũng trượt (`ts_end`). Còn nếu khác biệt nằm ở tin nhắn phía sau thì vẫn trúng phần trước đó (`ts_tail`; `needle` vị trí 1 đọc lại được 47,248 token của run trước; mọi lượt của agent Lab 2).
- **Hệ quả thực hành:** câu "đưa giá trị động xuống cuối" của bài học đúng, nhưng với Gemini "cuối" phải là **sau một tin nhắn đầu cố định**. Nhét vào cuối system, hay vào tin user duy nhất của một request một lượt, đều mất cache. Agent nhiều lượt như Lab 2 tự nhiên thoả điều kiện này.
- **Hai điều phụ:** lượng cache luôn dừng ở ~6,6K / 8,7K token (76%), không bao giờ gần 100%: có vẻ Gemini cache theo khối, phần đuôi lẻ không được tính. **Q6 đúng:** prefix 699 token không trúng lần nào (0/3). Ngưỡng thật nằm đâu đó giữa 699 và ~6,6K; Lab 3 chưa đo chính xác.



## Thí nghiệm 3 — subagent

### Dự đoán

- Q7 (context cửa sổ chính, token): direct ~`38,000–45,000` / generic ~`600–1,000` / focused ~`700–1,100`
- Q8 (điểm, câu generic trượt): `generic` khoảng **`0–1/5`** (chắc chắn trượt câu chi tiết `3, 4` vì bản tóm tắt chung 400 từ bỏ chi tiết nhỏ, và rất dễ trượt cả câu tổng hợp/đếm `1, 2, 5` vì không biết tiêu chí cần cộng/đếm); `direct` khoảng `2–4/5`; `focused` khoảng `3–5/5`.
- Q9 (direct có 5/5 không): Dự đoán **khó đạt `5/5`** — dễ trượt câu **tổng hợp (`1, 5`) hoặc đếm (`2`)** vì phải tự cộng nhiều con số rải rác trong ~40K token mà không có công cụ tính toán. Điều này cho thấy "đọc thẳng hết" không chỉ tốn context mà cũng có giới hạn về độ chính xác khi tổng hợp số liệu lớn.
- Q10 (focused tiết kiệm hay chỉ dời token): Trong bài toán 1 lượt hỏi này, `focused` **không tiết kiệm mà chỉ dời token sang subagent** (tổng input `subagent + chính` thậm chí nhỉnh hơn `direct` ~`800–1,200` token do cộng thêm bản tóm tắt + câu hỏi ở cửa sổ chính). Subagent chỉ thật sự tiết kiệm tổng token khi cửa sổ chính chạy **nhiều lượt tiếp theo** mà không phải kéo lại cả 40K token gốc.

### Kết quả

| Cách | Run | Context chính | Subagent đọc | Tổng input | Điểm | Câu trượt |
|---|---|---|---|---|---|---|
| direct | `20261222-191144-lab3-subagent-direct` | 62,294 | — | 62,294 | 2/5 | 1 (`1269` vs `1408`), 2 (`6` vs `9`), 5 (`1146` vs `932`) |
| generic | `20261222-191146-lab3-subagent-generic` | 509 | 62,170 | 62,679 | 1/5 | 1, 3, 4, 5 (đều trả `unknown`; đúng duy nhất câu 2 = `9`) |
| focused | `20261222-191149-lab3-subagent-focused` | 792 | 62,318 | 63,110 | 2/5 | 1 (`977` vs `1408`), 2 (`7` vs `9`), 5 (`805` vs `932`) |

Nhận xét về hai bản tóm tắt (`subagent_summary.md`):
- **`generic` (`20261222-191146-lab3-subagent-generic/subagent_summary.md`):** Tóm tắt đúng tinh thần báo cáo quản lý cấp cao (phân bố Severity, Root Cause, số sự cố theo Service, xu hướng chung). Tình cờ thống kê đúng `Expired Certificate: 9 incidents` (nên cửa sổ chính ăn điểm câu 2), nhưng bỏ sạch toàn bộ tổng phút downtime và 2 chi tiết nhỏ (`3.14.2`, `ap-southeast-7`), khiến cửa sổ chính trả `unknown` ở 4/5 câu.
- **`focused` (`20261222-191149-lab3-subagent-focused/subagent_summary.md`):** Tìm chính xác cả 2 câu chi tiết (`Vy` của `INC-1040`, `INC-1017`). Rất đáng chú ý ở **câu 1**: subagent trích xuất **đúng đủ 9 sự cố và 9 con số downtime của `export-queue`** (`115 + 34 + 170 + 148 + 163 + 150 + 181 + 210 + 237`, tổng thật bằng đúng **`1,408`**), nhưng lại **cộng nhẩm sai thành `977`**! Ở **câu 5**, có tất cả 8 sự cố SEV1; subagent cũng liệt kê 8, nhưng **một cái sai** (`INC-1003` là SEV2) và **sót** `INC-1039` (178 phút). Tổng 8 số nó liệt kê là `869`, nhưng nó lại ghi `805`, tức sai hai lần chồng lên nhau. Ở **câu 2**, liệt kê 7/9 sự cố, sót `INC-1010` và `INC-1028`. Thêm một chỗ sai nữa: ghi chú "`media-cdn` đứng thứ hai với 954 phút" cũng sai (thật ra thứ hai là `report-builder` 978, còn `media-cdn` có 875). *(Claude đối chiếu với dữ liệu sinh ra từ `make_incidents(50, 5)`.)* Cửa sổ chính tin nguyên con số `977` và `805` của subagent mà không cộng lại.

### So với dự đoán

- **Q7 (đúng tỉ lệ, lớn hơn số ước lượng tuyệt đối):** `direct` là **`62,294`** token (tương tự `needle.py`, log chat 50 file tốn ~1.6× ước tính 4 ký tự/token); `generic` còn **`509`** (giảm **122×**) và `focused` còn **`792`** (giảm **79×**) — nằm gọn trong dải dự đoán `600–1,100`.
- **Q8 (khớp rất sát):** `generic` đạt **`1/5`** (trượt 1, 3, 4, 5 đúng dự đoán, bất ngờ đúng câu 2 do tự thống kê nguyên nhân); `direct` đạt **`2/5`** và `focused` đạt **`2/5`** (đúng dự đoán ở `direct`, thấp hơn một chút so với kỳ vọng `3–5/5` ở `focused`).
- **Q9 (đúng dự đoán 100%):** `direct` không đạt `5/5` mà chỉ `2/5` — đúng cả 2 câu chi tiết (`3, 4`) và **trượt toàn bộ 3 câu tổng hợp & đếm (`1, 2, 5`)**. Điều này xác nhận đọc thẳng toàn bộ 62K token vẫn thất bại ở phép đếm/cộng nhiều mục nếu không có công cụ tính toán. *(Claude bổ sung: `direct` trả lời bằng 38 token output, không có token suy nghĩ nào được báo, nghĩa là model đưa ra tổng mà không tính từng bước. Dù vậy nó vẫn chọn đúng dịch vụ `export-queue`. Còn `focused` chép đúng cả 9 số rồi vẫn cộng sai. Vậy lỗi nằm ở **phép tính**, không phải ở chỗ đọc sót. Cho model một tool tính toán hoặc chạy code có sửa được không là câu hỏi của Module 2, Lab 3 chưa kiểm.)*
- **Q10 (đúng dự đoán 100%):** Tổng input của `focused` (`63,110`) **cao hơn `direct` (`62,294`) đúng `+816` token** — trong tác vụ 1 lượt, subagent **không tiết kiệm token mà chỉ dời token** ra khỏi cửa sổ chính (và chỉ bắt đầu tiết kiệm khi cửa sổ chính còn nhiều lượt hội thoại phía sau; đây là suy luận, Lab 3 không đo). Ngoài ra, `focused` còn cho thấy mặt trái của "tường lửa context": nếu subagent cộng sai hoặc sót mục (`977` thay vì `1,408`), cửa sổ chính sẽ kế thừa luôn sai số đó.



## Kết luận Lab 3

*(Claude viết sau khi chạy nốt 1b, 1b', 2c, 2d, 2e và đối chiếu mọi số với file run gốc.)*

| Thí nghiệm | Bài học nói | Lab 3 đo được trên `gemini-3.5-flash-lite` | Độ chắc |
|---|---|---|---|
| needle | Giữa context bị lu mờ; nhắc lại ở đuôi | Không có nhiễu: đúng ở mọi vị trí thử (2/2). Có 4 fact gần giống: đầu 3/3, giữa **0/3**, cuối log 2/3, tin cuối 2/3. Mọi lần sai đều chọn fact **gần giống nhất** | Thấp–vừa: n=3 mỗi vị trí, vị trí bị trộn với khoảng cách tới fact nhiễu |
| cache_probe | Cache khớp từng byte từ đầu; dấu thời gian ở đầu phá cache | Đúng với `ts_start` (0/5). Nhưng trên Gemini, giá trị động ở **cuối system** hay ở **tin user duy nhất** cũng phá cache (0/5 mỗi cái); chỉ đặt **sau một tin nhắn đầu cố định** mới giữ được (3/3). Cache tối đa ~76%; prefix 699 token không cache | Vừa: lặp lại được qua 3 run, nhưng cơ chế bên trong là giả thuyết |
| subagent | Subagent giữ context chính gọn; đổi lại chỉ còn những gì nó trả về | Context chính giảm 79–122× (62,294 → 509/792 token), tổng token input **không giảm** (+385/+816). Không có lời dặn: 1/5. Có lời dặn: tìm đúng cả hai chi tiết, nhưng các phép cộng và đếm sai, và cửa sổ chính nhận nguyên các số sai đó | Vừa cho số token (đo trực tiếp); thấp cho điểm (mỗi cách chạy 1 lần) |

**Ba điều mang sang Module 2:**

1. **Fact gần giống nguy hiểm hơn context dài.** Ở 52K token mà không có nhiễu, model tìm đúng. Có một fact cùng tên dự án là nó nhầm. Lab 1–2 cũng vậy (số của gói Pro bị lấy thay cho gói Free). Nên thiết kế kết quả tool sao cho thứ dễ nhầm không nằm cạnh nhau, chứ không chỉ cắt cho ngắn.
2. **Quy tắc cache phải kiểm trên đúng nhà cung cấp.** "Đưa giá trị động xuống cuối" đúng, nhưng "cuối" trên Gemini nghĩa là sau một tin nhắn đầu cố định. Không chạy thì không biết; một dòng trong bài học không thay được 29 request đo thật.
3. **Model đọc thì giỏi hơn tính.** Cả `direct` lẫn `focused` đều tìm đúng chi tiết, nhưng sai mọi phép cộng và đếm trên 8–9 số. Subagent dời lỗi sang chỗ khác chứ không sửa được nó. Đây là lý do cần **tool** (tính toán, chạy code), và cũng là chỗ bắt đầu Module 2.

**Còn mở (không chặn việc sang Module 2):** tách vị trí với khoảng cách tới fact nhiễu (needle); đo ngưỡng cache của Gemini trong khoảng 699–6,6K token; chạy lại subagent vài lần xem điểm có ổn định không; thử cho model một tool tính toán ở cách `direct`.
