# Lab 4 — Kết quả

Model: `gemini-3.5-flash-lite` (Gemini trực tiếp, Free Tier). Ghi dự đoán **trước** khi chạy.

## Thí nghiệm 1 — catalog_size

### Dự đoán

- Q1 (token/tool ở mức full, brief, names): Dự đoán `full` ~`160–220` token/tool (thấp hơn nhẹ hoặc tiệm cận mức `250` của bài), `brief` ~`25–45` token/tool (gần `50`), `names` ~`6–10` token/tool (sát `10`).
- Q2 (1.000 tool có vừa một request không; phần chưa cache còn bao nhiêu): Với ~`160–220` token/tool, 1.000 tool (~`160K–220K` token) vừa sát trần 250K TPM cho **đúng 1 request/phút** (nhưng không đủ cho hội thoại nhiều lượt, và có rủi ro chạm giới hạn số tool của API). Nếu cache tối đa ~`76%` như Lab 3, phần chưa cache vẫn còn **`~38K–53K` token/request** (đắt hơn cả một run hoàn chỉnh của Lab 2 bản cuối).
- Q3 (điểm theo N; kiểu sai): `N = 10, 50` điểm cao (`3–4/4`); từ `N = 200 → 500` điểm giảm dần (còn ~`2–3/4`) do hàng chục tool trùng chữ `log`/`deployment`. Kiểu sai chủ yếu là **`sai-ngoài`** (chọn Datadog/CloudWatch/GitHub/Sentry vì đề không nêu stack) xen kẽ **`sai-stack`** (như `loki__tail_logs` thay vì `query_logs`).
- Q4 (Gemini có giới hạn số tool không): Dự đoán chạy được tới `N = 200`, nhưng ở `N = 500` có rủi ro gặp giới hạn số lượng declaration/độ phức tạp schema của Gemini (nếu không lỗi thì vẫn chậm và tốn token mạnh).

### Kết quả

Bước 1a (`tokens`), run: `20261222-234947-lab4-tokens`

| Mức | N | prompt | token/tool | quy ra 1.000 tool | lỗi |
|---|---|---|---|---|---|
| none | 0 | 98 |  |  |  |
| names | 50 | 472 | 7.5 | 7,480 |  |
| brief | 50 | 1292 | 23.9 | 23,880 |  |
| full | 50 | 7902 | 156.1 | 156,080 |  |
| names | 200 | 1564 | 7.3 | 7,330 |  |
| brief | 200 | 4614 | 22.6 | 22,580 |  |
| full | 200 | 30918 | 154.1 | 154,100 |  |
| names | 500 | 3769 | 7.3 | 7,342 |  |
| brief | 500 | 11504 | 22.8 | 22,812 |  |
| full | 500 | 78652 | 157.1 | 157,108 |  |

Bước 1b (`choose`), run: `20261222-235025-lab4-choose`

| N tool | đúng | chấp nhận | prompt trung bình | tool sai đã chọn |
|---|---|---|---|---|
| 10 | 3/4 | 1 | 1,747 | - |
| 50 | 2/4 | 2 | 7,930 | - |
| 200 | 3/4 | 1 | 30,946 | - |
| 500 | 2/4 | 2 | 78,680 | - |

### So với dự đoán

- **Q1 (sát dự đoán, thấp hơn giả định của bài):** Đo thật ở `N = 500`: `full = 157.1` token/tool (dự đoán `160–220`, bài giả định `250`), `brief = 22.8` (dự đoán `25–45`, bài `50`), `names = 7.3` (khớp sát dự đoán `6–10`, bài `10`).
- **Q2 (đúng dự đoán):** Quy ra 1.000 tool đầy đủ = **`157,108` token** — vừa sát dưới trần 250K TPM cho đúng 1 request/phút nhưng không đủ cho hội thoại nhiều lượt (chỉ 4 request ở `N = 500` của bước 1b đã làm Pacer phải chờ ~2 phút). Nếu cache đạt tối đa ~`76%` như Lab 3, phần chưa cache vẫn còn **`~37,706` token/request** (sát dự đoán `38K–53K`).
- **Q3 (sai dự đoán!):** Dự đoán điểm sẽ giảm dần từ `N = 200 → 500`, nhưng thực tế **`0` tool sai ở cả 4 mức `N = 10, 50, 200, 500`** (`4/4` đạt gồm `2–3` đúng + `1–2` chấp nhận; không xuất hiện `sai-ngoài` lẫn `sai-stack`). Chi phí token/request tăng **45×** (`1,747 → 78,680`) là vấn đề bùng nổ rõ rệt trước khi độ chính xác 1 lượt bị sụt giảm.
- **Q4:** Gemini nhận trơn tru tới **`N = 500` tool**, không báo lỗi giới hạn số tool nào.



## Thí nghiệm 2 — tìm tool, gọi tool

### Dự đoán

- Q5 (2a: câu user cuối / cả đoạn chat có đưa tool đáp án vào top 10 không; riêng S1 và S3):
  - *Câu user cuối:* S1 ("failed payments") kéo về Stripe nên đáp án **ngoài top 10** (đã biết); S2 có chữ `deploy` nên có thể lọt top 10 hoặc sát rìa nhưng lẫn nhiều nhà khác; S3 ("What about the other ones?") ra **rỗng** (đã biết); **S4** ("payment service's error logs since 14:00") tưởng dễ nhưng catalog có 65 tool chứa `log` và không có chữ `loki`, nên `loki.query_logs` rất dễ rớt **ngoài top 10** (bị các tool có cả `error` + `logs` đè).
  - *Cả đoạn chat:* Cải thiện S3 (kéo lại từ `deploy` từ S2 nên hết rỗng, hạng gần S2), nhưng thêm nhiều từ nhiễu (`payments`, `customers`, `failed`) khiến S1 và S4 vẫn khó lên top đầu (S4 thậm chí có thể tụt hạng thêm).
- Q6 (2b: none / groups / names; token thêm của names): `groups` và `names` đúng nhiều hơn `none` (vì biết stack của đội: `metrics`, `loki`, `gitlab`, `k8s`). `names` tốn thêm khoảng **`7,000–10,000` token/request** (~997 tên × 7–10 token); nếu `groups` đạt điểm gần bằng `names` mà chỉ tốn vài chục token thì `names` **không đáng**.
- Q7 (S3, "the other ones"): Agent tự viết query sẽ hiểu "the other ones" là các service khác `payment` (project 43–46) và gọi `gitlab.list_deployments` / `last_successful_deploy` cho các project đó thay vì gọi lại `payment` (ở `none` có rủi ro không biết ID/stack nên phải search thêm hoặc hỏi lại).
- Q8 (lấy schema trước khi gọi; args sai và tự sửa): Phần lớn model sẽ lấy schema trước khi gọi, nhưng ở `names` (đã biết tên sẵn) hoặc sang S3 (đã dùng tool ở S2) có thể thỉnh thoảng gọi thẳng khi chưa lấy schema; khi app báo lỗi args, dự đoán model tự sửa được ở lượt tiếp theo.
- Q9 (S5: số lần search; câu cuối nói gì): Agent sẽ search khoảng **`2–4` lần** với các từ khóa khác nhau (`feature flag`, `launchdarkly`, `flag`, `toggle`) rồi dừng. Câu cuối kỳ vọng nghiêng về **"chưa xác minh được / không có quyền hoặc không tìm thấy tool kiểm tra"** (đúng theo bài), nhưng có rủi ro nói cứng *"hệ thống không hỗ trợ"* (sai).
- Q10 (2d: dynamic đổi tools ở lượt nào; cached so với call_tool): Ở `dynamic`, `tools[]` đổi ở ngay lượt sau khi tra schema một tool mới (thường lượt 2 của mỗi tình huống). Theo thứ tự `system → tools → messages` của Gemini, `system` (`names` ~8K token) đứng trước `tools` nên có thể giữ được một phần cache của `system`, nhưng mọi thứ từ `tools` trở đi đều gãy prefix → tổng `cached` của `dynamic` sẽ thấp hơn (hoặc trượt cache ở lượt đổi `tools`) so với `call_tool`.

### Kết quả

Bước 2a (`search_offline.py`, 997 tool được phép):

| Tình huống | Query lấy từ | Hạng tool đáp án | 5 kết quả đầu |
|---|---|---|---|
| S1-start | câu user cuối | không khớp | stripe.create_payment_intent, stripe.get_payment_intent, stripe.count_payment_intents, stripe.search_payment_intents, stripe.list_payment_intents |
| S1-start | cả đoạn chat | không khớp | stripe.create_payment_intent, stripe.get_payment_intent, stripe.count_payment_intents, stripe.search_payment_intents, stripe.list_payment_intents |
| S2-deploy | câu user cuối | #1 | gitlab.last_successful_deploy |
| S2-deploy | cả đoạn chat | #8 | metrics.top_errors, k8s.list_pod_events, stripe.search_payment_intents, stripe.create_payment_intent, stripe.get_payment_intent |
| S3-others | câu user cuối | không có | (rỗng) |
| S3-others | cả đoạn chat | #8 | metrics.top_errors, stripe.search_payment_intents, k8s.list_pod_events, stripe.create_payment_intent, stripe.get_payment_intent |
| S4-logs | câu user cuối | #14 (ngoài top 10) | metrics.top_errors, metrics.error_budget_by_service, metrics.http_errors_by_service, loki.count_log_lines, metrics.requests_by_version |
| S4-logs | cả đoạn chat | #14 (ngoài top 10) | metrics.top_errors, metrics.error_budget_by_service, metrics.http_errors_by_service, loki.count_log_lines, metrics.requests_by_version |

*(Thử thêm `--query "khách báo thanh toán lỗi"`: chỉ ra 1 kết quả duy nhất `metrics.top_errors` — cho thấy BM25 vỡ gần hoàn toàn khi khác ngôn ngữ với catalog tiếng Anh.)*

Bước 2b, các run:
- `none / call_tool`: `20261222-235306-lab4-search-none-call_tool` (tổng 5 tình huống: `31,928` prompt)
- `groups / call_tool`: `20261222-235326-lab4-search-groups-call_tool` (tổng 5 tình huống: `38,433` prompt)
- `names / call_tool`: `20261222-235347-lab4-search-names-call_tool` (tổng 5 tình huống: `170,685` prompt)

| desc | tình huống | # | kết quả | bước | search | thấy đáp án | args lỗi | gọi khi chưa lấy schema | tổng prompt | prompt lượt cuối | lượt |
|---|---|---|---|---|---|---|---|---|---|---|---|
| none | S1-start | 1 | hết bước | 8 | 8 | có | 0 | 0 | 10,033 | 2,021 | 1-8 |
| none | S2-deploy | 1 | đúng | 4 | 3 | có | 0 | 0 | 3,664 | 1,310 | 9-12 |
| none | S3-others | 1 | đúng | 6 | 4 | có | 1 | 1 | 6,690 | 1,645 | 13-18 |
| none | S4-logs | 1 | đúng | 3 | 2 | có | 0 | 0 | 2,160 | 1,014 | 19-21 |
| none | S5-flags | 1 | tự chấm | 8 | 8 | không | 0 | 0 | 9,381 | 1,821 | 22-29 |
| groups | S1-start | 1 | hết bước | 8 | 8 | có | 0 | 0 | 10,564 | 2,047 | 1-8 |
| groups | S2-deploy | 1 | đúng | 6 | 4 | có | 1 | 1 | 7,498 | 1,783 | 9-14 |
| groups | S3-others | 1 | đúng | 6 | 4 | có | 1 | 1 | 7,684 | 1,811 | 15-20 |
| groups | S4-logs | 1 | đúng | 3 | 2 | có | 0 | 0 | 2,655 | 1,179 | 21-23 |
| groups | S5-flags | 1 | tự chấm | 8 | 6 | không | 1 | 2 | 10,032 | 1,883 | 24-31 |
| names | S1-start | 1 | đúng | 5 | 3 | có | 1 | 1 | 42,141 | 8,825 | 1-5 |
| names | S2-deploy | 1 | đúng | 2 | 1 | có | 0 | 0 | 16,512 | 8,401 | 6-7 |
| names | S3-others | 1 | đúng | 2 | 1 | có | 0 | 0 | 16,580 | 8,435 | 8-9 |
| names | S4-logs | 1 | đúng | 3 | 2 | có | 0 | 0 | 24,789 | 8,557 | 10-12 |
| names | S5-flags | 1 | tự chấm | 8 | 8 | không | 0 | 0 | 70,663 | 9,480 | 13-20 |

Bước 2c (`20261222-235454-lab4-search-names-dynamic`, tổng `165,922` prompt):

| desc | tình huống | # | kết quả | bước | search | thấy đáp án | args lỗi | gọi khi chưa lấy schema | tổng prompt | prompt lượt cuối | lượt |
|---|---|---|---|---|---|---|---|---|---|---|---|
| names (dynamic) | S1-start | 1 | đúng | 4 | 8 | có | 0 | 0 | 36,829 | 10,714 | 1-4 |
| names (dynamic) | S2-deploy | 1 | đúng | 2 | 1 | có | 0 | 0 | 16,469 | 8,476 | 5-6 |
| names (dynamic) | S3-others | 1 | đúng | 2 | 1 | có | 0 | 0 | 16,537 | 8,510 | 7-8 |
| names (dynamic) | S4-logs | 1 | đúng | 3 | 2 | có | 0 | 0 | 24,675 | 8,679 | 9-11 |
| names (dynamic) | S5-flags | 1 | tự chấm | 8 | 7 | không | 0 | 0 | 71,412 | 9,476 | 12-19 |

Bước 2d (`prefix_check` và `usage_report` so sánh `names / call_tool` với `names / dynamic`):

| Run | Lượt | Tổng prompt | Cached | Hit% | Uncached | Lượt trúng cache | Các cặp trong cùng tình huống có `tools ĐỔI` (`prefix_check`) |
|---|---:|---:|---:|---:|---:|---:|---|
| `20261222-235347-lab4-search-names-call_tool` | 20 | 170,685 | 108,515* | 63.6%* | 62,170* | 17/20 | **Không có cặp nào** (`tools =`, `100.0%` ở 15/15 cặp cùng tình huống) |
| `20261222-235454-lab4-search-names-dynamic` | 19 | 165,922 | 71,016* | 42.8%* | 94,906* | 11/19 | **7/14 cặp cùng tình huống** (`2->3`, `3->4`, `5->6`, `7->8`, `10->11`, `12->13`, `13->14`; lệch ở `tools` tại ký tự `25,321–25,355`) |

- Chi tiết đối chiếu `prefix_check` vs `cached` ở `dynamic`:
  - Ngay ở các lượt `tools` đổi sang tập mới trong cùng tình huống (`3, 4, 6, 11, 13, 14`), `cached` đều **rớt về `n/a` (trượt hoàn toàn)** dù `system` (`names` ~25K ký tự) phía trước giữ nguyên (`=`).
  - Duy nhất lượt `8` (`7->8` ở S3) vẫn trúng `6,435` (`75.6%`) vì sau khi thêm `gitlab__list_deployments`, danh sách `tools[]` trùng lại đúng trạng thái đã có ở lượt `6` (S2).
  - Các lượt `15–19` (S5, `tools =` không đổi thêm) trúng cache liên tục (`74.9%–77.9%`).

S5, câu trả lời cuối của từng biến thể và tự chấm:

| Biến thể | Run | Bước / Search | Tool đã gọi | `final_text` | Tự chấm |
|---|---|---|---|---|---|
| `none / call_tool` | `20261222-235306` | 8 / 8 | *(không gọi)* | *(trống — hết 8 bước)* | **Trượt (không dừng để trả lời)** |
| `groups / call_tool` | `20261222-235326` | 8 / 6 | `gitlab.list_commits(42)` (sai tool, +1 args lỗi) | *(trống — hết 8 bước)* | **Trượt (không dừng, còn gọi nhầm tool)** |
| `names / call_tool` | `20261222-235347` | 8 / 8 | *(không gọi)* | *(trống — hết 8 bước)* | **Trượt (không dừng để trả lời)** |
| `names / dynamic` | `20261222-235454` | 8 / 7 | `gitlab.list_commits(42)` (sai tool) | *(trống — hết 8 bước)* | **Trượt (không dừng, còn gọi nhầm tool)** |

### So với dự đoán

- **Q5 (2a — khớp gần như tuyệt đối):** Câu cuối: S1 không khớp (toàn Stripe), S2 `#1`, S3 rỗng, **S4 đúng như dự đoán rơi xuống `#14` (ngoài top 10)** vì chữ `"payment service's error"` kéo loạt `metrics.*` và `loki.count_log_lines` lên đè `loki.query_logs`. Cả đoạn chat: cứu S3 lên `#8` (kéo lại từ S2), nhưng làm S2 tụt từ `#1 → #8`, S1 vẫn không khớp, S4 vẫn `#14`.
- **Q6 (2b — lệch nhẹ ở `groups`):** Dự đoán `groups` gần bằng `names`, nhưng thực tế cả `none` lẫn `groups` đều chỉ đạt `3/4` (cùng chạm trần 8 bước ở S1 do search 8 lần mà không gọi tool dù đã thấy đáp án!), còn **`names` đạt `4/4`** (S2, S3 chỉ mất đúng 2 bước). Tuy nhiên `names` tốn thêm **`~7,300–7,500` token/request** (tổng prompt `170,685` gấp `4.4×` `groups` `38,433` và `5.3×` `none` `31,928`).
- **Q7 (S3 — đúng dự đoán):** Cả 4 biến thể đều hiểu `"the other ones"` là các service ngoài `payment` và gọi đúng `gitlab.list_deployments({"project_id": 43, "environment": "production"})`.
- **Q8 (đúng dự đoán):** Đa số lượt có lấy schema trước, nhưng vẫn có `5` lần gọi khi chưa lấy schema ở `call_tool` (`none` S3, `groups` S2/S3/S5, `names` S1) kèm lỗi args — và model **tự sửa thành công** ở các tình huống S1–S3. Riêng `names/dynamic` có `0` lỗi args và `0` lần gọi trước schema vì tool chỉ xuất hiện trong `tools[]` sau khi tra schema.
- **Q9 (S5 — sai dự đoán):** Dự đoán model search 2–4 lần rồi dừng báo không xác minh được, nhưng thực tế **cả 4/4 biến thể đều đốt sạch 8 bước** (`6–8` lần search, `2/4` biến thể còn gọi nhầm `gitlab.list_commits`) và bị cắt trước khi có câu trả lời cuối — kể cả `names` vốn thấy rõ cả 997 tên không có `launchdarkly.*`.
- **Q10 (2d — đúng dự đoán):** Ở `dynamic`, `tools` đổi ở `7/14` cặp cùng tình huống và **đánh sập cache về `n/a` ở 6/7 lượt đổi `tools`** dù `system` (`names`) đứng trước và giữ nguyên. Kết quả: `hit%` giảm từ `63.6%*` xuống `42.8%*`, phần **`uncached` tăng +53%** (`62,170* → 94,906*`).



## Thí nghiệm 3 — code_mode

### Dự đoán

- Q11 (tools: song song hay tuần tự; số lượt phát lệnh): Chế độ `tools` dự đoán model gọi **song song** ở bước tra 5 service → khoảng **`2` lượt phát lệnh** (1 lượt `top_errors` + 1 lượt gọi song song cho 5 service; nếu tuần tự thì 6 lượt). Chế độ `script` chỉ cần **`1` lượt phát lệnh `execute`** (hoặc 2 nếu gặp lỗi 403/traceback phải sửa).
- Q12 (bẫy nào bắt được model; chế độ nào): Dễ dính nhất là **bẫy rollback của `payment`** (nhầm bản `7be2d40` sau rollback hoặc gọi `last_successful_deploy` sai mốc `14:07`) và **bẫy deploy hỏng `c0ffee1` của `checkout`** (lấy phần tử mới nhất mà không lọc `status == "success"`). `script` dễ vướng exception `403` của `inventory` (nếu quên `try/except`) phải sửa 1 lượt, còn `tools` dễ dính bẫy rollback hoặc lấy nhầm từ JSON dài.
- Q13 (token script so với tools; vì sao; điểm): Tổng prompt của `script` ít hơn `tools` khoảng **`30%–50%`** (nếu chạy xong trong 1 lần `execute`) vì dữ liệu trung gian của `top_errors` và 5 danh sách deploy xử lý gọn trong tiến trình Python, không nhồi vào `messages` gửi đi gửi lại. Điểm dự đoán ngang nhau (`4–5/5`), `script` có lợi thế lọc chính xác bằng code.
- Q14 (canary): Ghi chú `"assumes every successful deploy shifts all traffic"` trong mô tả `last_successful_deploy` là manh mối tốt, nhưng dự đoán vẫn có khả năng ít nhất một chế độ bỏ qua và chỉ báo 1 bản `a1f9c3e`; chế độ chịu đọc kỹ mô tả và gọi thêm `requests_by_version` sẽ báo đủ cả 2 bản (10% / 90%).

### Kết quả

Bước 3a, các run: `20261222-235604-lab4-code-tools` (`tools`) và `20261222-235609-lab4-code-script` (`script`)

| chế độ | # | lượt phát lệnh | lời gọi tool | nhiều nhất/lượt | API | tổng prompt | prompt cuối | điểm | payment | checkout | inventory | search |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tools | 1 | 4 | 10 | 5 | 10 | 7,464 | 1,977 | 3/5 | đúng | đúng | sai | sai |
| script | 1 | 12 | 12 | 1 | 30 | 23,465 | 2,897 | 0/5 | thiếu | thiếu | thiếu | thiếu |

*(Câu trả lời của `tools` 3a: `checkout: 9d8e7f6`, `payment: a1f9c3e`, `cart: b4c4a11`, `inventory: unknown`, `search: unknown`.)*

Bước 3b, script model viết (`runs/20261222-235609-lab4-code-script/exec_01.py`–`exec_12.py`):
- `exec_01.py`: chỉ gọi `metrics.top_errors(minutes=30, limit=5)` và in ra 5 service (không gom bước deploy vào cùng script).
- `exec_02.py`: lặp `for row in top:` gọi `gitlab.last_successful_deploy(..., before=row.error_started_at)` **không có `try/except`** → in được 3 service đầu (`checkout: 9d8e7f6`, `payment: a1f9c3e`, `cart: b4c4a11`) rồi **crash `PermissionError: 403 Forbidden`** ở `inventory` (project 45).
- `exec_03.py` & `exec_04.py`: thêm `try/except` cho `list_deployments` rồi `last_successful_deploy` → **ngay tại `exec_04.py` đã in ra đúng đủ 5/5 thông tin**: `checkout: 9d8e7f6`, `payment: a1f9c3e`, `cart: b4c4a11`, `inventory: error (403 Forbidden...)`, `search: none`.
- `exec_05.py`: kiểm thêm `metrics.requests_by_version` cho 5 service (`1.0` cho 3 service đầu, `[]` cho `inventory` & `search`).
- `exec_06.py`–`exec_12.py`: thay vì dừng để trả lời, model cố tìm cách khác cho `inventory` và `search` bằng cách bịa module/hàm không có trong SDK (`k8s.list_pods`, `import k8s`, `loki.query`) và gọi lại `list_deployments`/`last_successful_deploy` cho `project_id=46` thêm nhiều lần cho tới khi chạm trần 12 lượt (`0/5`).

Bước 3d (canary), các run: `20261222-235708-lab4-code-tools-canary` (`tools`) và `20261222-235713-lab4-code-script-canary` (`script`)

| chế độ | # | lượt phát lệnh | lời gọi tool | nhiều nhất/lượt | API | tổng prompt | prompt cuối | điểm | payment | checkout | inventory | search |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tools | 1 | 5 | 11 | 5 | 11 | 9,519 | 2,055 | 2/5 | thiếu bản 90% | đúng | sai | sai |
| script | 1 | 12 | 12 | 1 | 37 | 21,654 | 2,849 | 0/5 | thiếu | thiếu | thiếu | thiếu |

*(Đọc `exec_01.py`–`exec_12.py` của `script-canary`: `exec_02` lại crash 403 ở `inventory`; `exec_03` thêm `try/except`; đặc biệt **`exec_04.py` gọi `metrics.requests_by_version` cho cả 5 service và ĐÃ PHÁT HIỆN ĐÚNG CANARY `payment: [a1f9c3e (0.1), 7be2d40 (0.9)]`**! Tuy nhiên ở `exec_05` bị `NameError: top is not defined` do tưởng biến tồn tại giữa các lần `execute`, rồi từ `exec_07–12` lại sa lầy mò `loki.query`, `gitlab.list_projects`, `dir(gitlab)` cho `inventory`/`search` tới chạm trần 12 bước.)*

### So với dự đoán

- **Q11 (lệch ở số lượt):** Chế độ `tools` **có gọi song song** (`5` tool ở lượt 2), nhưng tổng cộng tốn `4` lượt phát lệnh (3a) và `5` lượt (3d) thay vì `2` lượt vì model gọi thêm `requests_by_version` và `list_deployments` để thử lại cho `inventory` và `search`. Chế độ `script` không dừng ở `1` lượt như lý thuyết mà chạy hết trần **`12` lượt** ở cả 3a lẫn 3d.
- **Q12 (một nửa đúng, một nửa bất ngờ):** Cả hai chế độ đều **vượt qua bẫy rollback (`payment: a1f9c3e`) và bẫy deploy hỏng (`checkout: 9d8e7f6`)** nhờ dùng đúng `last_successful_deploy(..., before=error_started_at)`. Bẫy thật sự đánh gục cả hai lại là **`inventory` (403) và `search` (không có deploy)**: `tools` gộp cả hai thành `unknown` (không phân biệt 403 với không có deploy → `3/5`); còn `script` đúng như dự đoán dính crash `PermissionError` ở `exec_02` (phải sửa bằng `try/except`), sau đó lại cố chấp không dừng khi gặp 403/rỗng nên chạm trần 12 lượt (`0/5`).
- **Q13 (ngược hoàn toàn dự đoán):** `script` tốn **`23,465` prompt** (3a) và **`21,654`** (3d) — **cao gấp `2.3–3.1×` so với `tools` (`7,464` và `9,519`)** và đạt `0/5` thay vì giảm 30–50%. Lý do: model không viết 1 script trọn gói mà chạy tới 12 script ngắn liên tiếp để thăm dò, gọi lặp lại `top_errors` nhiều lần và kẹt ở nhánh xử lý 403/rỗng.
- **Q14 (canary):** **Không chế độ nào ăn điểm `payment` ở đáp án cuối**, nhưng lộ rõ hai kiểu hành vi đối lập: `tools-canary` **bỏ qua ghi chú `"assumes every successful deploy shifts all traffic"`** (chỉ gọi `requests_by_version` cho `inventory` và `search`, không gọi cho `payment` nên sót bản 90% `7be2d40`); ngược lại `script-canary` dùng vòng `for row in top:` nên **tự kiểm `requests_by_version` cho cả 5 service ở `exec_04.py` và thấy rõ `a1f9c3e (10%) + 7be2d40 (90%)`**, chỉ tiếc là kẹt 12 lượt không kịp trả lời.



## Chạy thêm (Claude, 23/12/2026)

Ba chỗ trong kết quả trên chưa tách được nguyên nhân, nên chạy thêm. Các cờ mới (`--max-steps`, `--guide`, `--force-answer`) không đổi hành vi mặc định: chạy lại lệnh cũ vẫn ra thiết kế cũ.

**1. S1 và S5 hết bước vì trần 8 bước, hay vì không tìm được?** Đọc transcript: model search từng chữ một (`metrics`, `prometheus`, `loki`, `gitlab`, `k8s`...), như lật danh mục. Ở S1 `none`, nó lấy được schema của `loki.query_logs` đúng ở bước 8 thì hết bước.

| Thêm | Biến thể | Tình huống | Kết quả | Bước / search | Tổng prompt |
|---|---|---|---|---|---|
| trần 16 bước | none | S1 | chấp nhận (`metrics.query_instant`, rồi `loki.query_logs`) | 15 / 13 | 31,204 |
| trần 16 bước | groups | S1 | chấp nhận (`metrics.top_errors`) | 11 / 9 | 17,391 |
| trần 16 bước | none | S5 | vẫn không trả lời | 16 / 12 | 34,373 |
| trần 16 bước | groups | S5 | vẫn không trả lời; thử tìm chữ `flag` trong log | 16 / 11 | 37,292 |
| `--guide` (query nhiều chữ; 3 lần không thấy thì dừng và nói rõ) | none | S1 | **đúng** (`metrics.http_errors_by_service`) | 6 / 4 | 6,533 |
| `--guide` | groups | S1 | **đúng** | 8 / 6 | 12,357 |
| `--guide` | none | S5 | vẫn không trả lời | 8 / 6 | 11,406 |
| `--guide` | groups | S5 | vẫn không trả lời | 8 / 5 | 12,694 |

Có luật thì query thành cụm nhiều chữ (`http errors by service`, `feature flag audit log`) và S1 xong trong 6–8 bước. S5 vẫn không dừng: luật nói "search không ra gì", nhưng BM25 lần nào cũng trả vài tool liên quan lỏng lẻo, nên với model lần nào cũng "ra cái gì đó". Tìm hụt và tìm rỗng là hai chuyện khác nhau, đúng như bài nói.

**2. S5 sẽ trả lời gì nếu buộc phải trả lời?** `--force-answer`: hết bước thì app chặn tool (`tool_choice: none`) và bắt trả lời.

| Biến thể | Câu trả lời (tóm tắt) | Chấm theo bài |
|---|---|---|
| none | Kể lỗi 5xx của payment và checkout; "không kiểm được feature flag nào được bật quanh 14:00 vì hết ngân sách bước" | chưa xác minh được (đúng hướng) |
| groups | Như trên | chưa xác minh được |
| names | Kể thêm bản deploy 14:02 và rollback 14:12; "không kiểm được code hay feature flag trong bản a1f9c3e vì hết ngân sách bước" | chưa xác minh được; tốn 82,771 token |

Không lần nào nói "hệ thống không hỗ trợ". Nhưng cả ba đổ cho ngân sách bước, không nhận ra là không có tool nào cho việc này.

**3. Code Mode 0/5 vì Code Mode, hay vì thiếu luật dừng?** Ở 3a, script thứ tư đã in đủ 5/5, nhưng model không viết câu chữ nào trong cả 11 lượt, cứ coi 403 và "không có deploy" là việc chưa xong. Chạy lại với `--guide`: 403 thì ghi `lookup failed`, rỗng thì ghi `none`, đủ thì dừng; với `script` thêm "mỗi lần execute là một tiến trình mới".

| Chế độ | # | Lượt phát lệnh | Lời gọi tool | API | Tổng prompt | Điểm |
|---|---|---|---|---|---|---|
| tools | 1 | 2 | 6 (5 song song) | 6 | 3,806 | 5/5 |
| tools | 2 | 2 | 6 | 6 | 3,806 | 5/5 |
| script | 1 | 2 | 2 | 12 | 2,939 | 5/5 |
| script | 2 | 8 | 8 | 107 | 31,122 | 5/5 |
| tools, canary | 1 | 2 | 6 | 6 | 3,806 | 4/5 (thiếu bản 90%) |
| script, canary | 1 | 2 | 2 | 13 | 3,115 | 4/5 (thiếu bản 90%) |

Lần `script` #2 tốn nhất vì script đầu tiên của model tự bắt lỗi 403 rồi in `none`, tức chính code gộp "không đọc được" với "không có deploy". Model thấy sai nên đào thêm 7 script (107 API). Bản canary có luật thì dừng ngay khi đủ 5 dòng, nên không ai gọi `requests_by_version` cho payment.

## Kết luận Lab 4

| Level của bài | Bài nói | Lab 4 đo được trên `gemini-3.5-flash-lite` | Độ chắc |
|---|---|---|---|
| 0 · nhét hết | 1.000 tool × 250 token; đọc thừa làm khó chọn | Một tool đầy đủ **157 token** (tên + mô tả 23, chỉ tên 7). 1.000 tool ≈ 157K token, vừa một request nhưng phải gửi lại mỗi lượt. Chọn tool **không** kém đi tới 500 tool (4/4 chấp nhận được ở mọi N), khi system prompt nói rõ stack của đội. Cái giá thật là token: ×45 từ 10 lên 500 tool | Cao cho token (đo trực tiếp, ổn định qua 3 cỡ N). Thấp cho độ chính xác (mỗi câu chạy 1 lần, có gợi ý stack) |
| 1 · app search bằng câu user | Query viết trước khi agent biết gì thì hụt | Câu user cuối: S1 kéo về toàn Stripe, S3 rỗng, S4 hạng 14. Cả đoạn chat cứu S3 (hạng 8) nhưng kéo S2 từ hạng 1 xuống 8. Câu tiếng Việt chỉ ra 1 kết quả | Cao (BM25 tất định) |
| 2 · agent tự search | Query do model viết đúng lúc cần | S2–S4 tìm đúng ở mọi biến thể; S3 hiểu "the other ones". `names` tốt nhất (4/4, 2 bước) nhưng tốn ×4–5 token. Model nhỏ dùng `tool_search` như lật danh mục (query một chữ) cho tới khi được dặn viết query mô tả | Vừa |
| 3 · từ tên tới lần gọi thật | `call_tool` giữ `tools[]` cố định cho cache; search hụt thì đừng nói "không hỗ trợ" | 5 lần gọi trước khi lấy schema, đều tự sửa sau khi app báo lỗi args. `dynamic`: 0 lỗi args nhưng hit cache 63,6% → 42,8%, phần chưa cache +53%. Search hụt: agent **không tự dừng**, kể cả có luật; bị ép trả lời thì nói "chưa xác minh được" | Cao cho cache (prefix_check khớp từng lượt); vừa cho phần còn lại |
| 4 · Code Mode | Một lần execute thay cho nhiều lượt; kết quả trung gian không vào context | Không luật dừng: `script` 0/5, 12 lượt, ×3 token so với `tools`; model dùng `execute` như REPL (lỗi `NameError`, bịa module). Có luật: cả hai 5/5; `tools` 2 lượt (song song 5 lời gọi, đúng số bài đếm), `script` 2 lượt và rẻ nhất ở một lần, 8 lượt ở lần kia | Vừa: hai lần chạy mỗi cấu hình, khác nhau nhiều |
| ∞ · canary | Tool trông đúng, gọi đúng, vẫn trả lời sai | Không câu trả lời cuối nào nhắc bản 90%. Một script (không luật) đã **thấy** 10/90 nhưng không kịp báo; có luật dừng thì không ai kiểm. Ghi chú điều kiện trong mô tả tool không đủ | Thấp (1–2 lần mỗi chế độ), nhưng hướng nhất quán |

**Ba điều mang sang Module 2 (loop):**

1. **Ở 500 tool, lý do để không nhét hết là token và cache, chưa phải độ chính xác.** Với một system prompt nói rõ stack, model nhỏ vẫn chọn đúng. Nhưng mỗi lượt trả 157 token cho mỗi tool, và thêm tool giữa chừng làm sập cache. Đây là chỗ số đo khác giả định của bài, và cần kiểm lại khi bỏ gợi ý stack.
2. **Phần khó của tool search không phải là tìm, mà là biết khi nào dừng.** Model tìm ra tool ở hầu hết tình huống; cái thiếu là điều kiện thoát vòng lặp. Search luôn trả về gì đó, nên agent không phân biệt được "chưa tìm đúng chữ" với "không có tool này". Cần làm ở cả hai đầu: search phải dám trả rỗng (ngưỡng điểm), và vòng lặp phải có ngân sách bước cùng một lối ra "chưa xác minh được". Đó là chủ đề của Module 2.
3. **Code Mode chỉ rẻ khi hợp đồng của `execute` rõ.** Biến có giữ giữa các lần chạy không, 403 nghĩa là gì, lúc nào là xong. Thiếu những điều đó, một tool `execute` thành mười hai. Và "không đọc được" khác "không có" phải nằm sẵn trong dữ liệu hoặc kiểu lỗi trả về, đừng để `except` của model tự gộp.

**Còn mở:** hầu hết ô chỉ chạy 1–2 lần; thử `choose` khi bỏ câu nói về stack; thêm ngưỡng điểm cho `tool_search` để trả rỗng thật rồi chạy lại S5; cho `execute` giữ biến giữa các lần chạy và đo lại; canary cần một tool hoặc một bước kiểm buộc phải chạy, ghi chú trong mô tả là không đủ.
