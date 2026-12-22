# Lab 4 — Kế hoạch: agent có 1.000 tool

Dựa trên bài đọc thêm *AI agent của bạn có 1.000 tools. Giờ làm sao?* (CloudThinker, câu hỏi phỏng vấn 02). Mỗi level của bài thành một câu hỏi đo được trên cùng một sự cố: khách báo thanh toán lỗi; payment lên bản mới lúc 14:02, lỗi từ 14:07, rollback lúc 14:12.

Cách làm giống Lab 3: đọc câu hỏi, **ghi dự đoán vào `RESULT.md` trước khi chạy**, chạy thử bằng mock, chạy thật trên Gemini, rồi so. Lệnh chạy từ `context/src`; thêm `LLM_PROVIDER=mock` phía trước để chạy thử miễn phí.

## Thế giới giả (`world.py`)

Xem nhanh: `python lab4_tools/world.py`.

- **Catalog 1.000 tool**, đã bỏ trùng tên.
  - Tool của đội: `metrics.*` (Prometheus), `loki.*`, `gitlab.*`, `k8s.*`.
  - Phần còn lại là 40 integration đang kết nối nhưng đội không dùng cho service production: Datadog, CloudWatch, GitHub, Sentry, Stripe...
  - 65 tên chứa chữ `log`, 26 tên chứa `deployment`. Đây là cảnh "50 tool mang chữ logs" của bài.
- **Tool đúng và tool gần đúng đặt cạnh nhau:**
  - `loki.query_logs` (log đã lưu) với `loki.tail_logs` (chỉ log mới từ giờ trở đi).
  - `gitlab.list_deployments` với `gitlab.list_pipelines` và `github.list_deployments`.
  - `metrics.http_errors_by_service` với `metrics.http_requests_by_service`.
- **Ba tool `launchdarkly.*`** (feature flag) có trong catalog nhưng user này không có quyền. Search không trả ra, gọi thì báo không có tool.
- **Dữ liệu GitLab:**
  - payment (42) có bẫy rollback.
  - checkout (43) có bẫy deploy hỏng: lần deploy gần nhất trước lúc lỗi bị failed.
  - inventory (45) trả 403.
  - search (46) không có lần deploy nào.
- **Tên tool trong `tools[]` dùng `__` thay dấu chấm** (`gitlab__list_deployments`), vì tên hàm kiểu OpenAI không cho dấu chấm. Đã thử: Gemini nhận được cả `__` lẫn tham số kiểu object không khai báo field.

## Thí nghiệm 1 — `catalog_size.py`: nhét hết vào (Level 0)

**Bài nói:**
- 1.000 tool × 250 token = 250K token (tên 10, mô tả 40, schema 200; số giả định của bài).
- Đọc thừa còn làm model khó chọn hơn.
- Cache rẻ hơn nhưng không giúp chọn.

**Hai chế độ:**

| Chế độ | Làm gì | Ghi lại |
|---|---|---|
| `tokens` | Một request "Reply OK" cho mỗi mức: `none`; `names` (chỉ tên, trong system); `brief` (tên + mô tả, trong system); `full` (đủ schema, trong `tools[]`), với N = 50, 200, 500 | Token/tool thật ở mỗi mức, quy ra 1.000 tool để so với bảng của bài |
| `choose` | N tool đầy đủ trong `tools[]`, 4 câu hỏi (lỗi HTTP, log, deploy, pod restart), chấm tool đầu tiên model gọi | Điểm đúng theo N, tool sai đã chọn |

Tập N tool luôn có tool đáp án. Phần còn lại rút ngẫu nhiên từ catalog, nên N càng lớn càng nhiều tool trùng chữ.

**Các bước:**

| Bước | Lệnh | Token ước tính |
|---|---|---|
| 1a | `python lab4_tools/catalog_size.py tokens` | ~130K ước tính (thật có thể gấp 1,5–2) |
| 1b | `python lab4_tools/catalog_size.py choose` | ~450K ước tính, khoảng 4–6 phút vì Pacer chờ |
| 1c (tuỳ chọn) | `python lab4_tools/catalog_size.py choose --sizes 10,500 --trials 3` | ~900K, chỉ làm nếu 1b cho thấy khác biệt nhỏ |

Không có bước 1.000 tool trong `tools[]`: theo ước tính 4 ký tự/token đã là ~143K. Nếu tỉ lệ thật gấp ~1,7 như Lab 3 thì là ~240K, sát mức 250K/phút của Free Tier. Bước 1a sẽ cho biết có vừa không.

**Câu hỏi cần đoán trước:**
- Q1. Một tool đầy đủ tốn bao nhiêu token thật? Chỉ tên, và tên + mô tả, thì bao nhiêu? So với 250 / 50 / 10 của bài.
- Q2. Theo số đo của 1a, 1.000 tool đầy đủ có vừa một request Free Tier không? Nếu cache được (Lab 3: tối đa ~76%), mỗi request còn phải trả bao nhiêu token chưa cache?
- Q3. Điểm chọn đúng ở N = 10, 50, 200, 500. Có giảm không, giảm từ đâu? Khi sai thì sai kiểu nào: `sai-stack` (đúng nhà, sai việc) hay `sai-ngoài` (nhà khác)?
- Q4. Gemini có giới hạn số tool trong một request không? Nếu có lỗi API ở N nào đó, ghi nguyên văn lỗi.

## Thí nghiệm 2 — tìm tool, rồi gọi tool (Level 1–3)

Năm tình huống (`scenarios.py`), dịch từ đoạn chat trong bài:

| Tình huống | Câu cuối của user | Tool đáp án |
|---|---|---|
| S1-start | "Customers have been reporting failed payments for a while now. Can you check?" | `metrics.http_errors_by_service` (chấp nhận: `top_errors`, PromQL, alerts, `loki.query_logs`) |
| S2-deploy | "OK, did anyone deploy anything before that?" | `gitlab.list_deployments` / `last_successful_deploy` |
| S3-others | "What about the other ones?" | như S2, nhưng project phải là 43–46, không phải payment |
| S4-logs | "Show me the payment service's error logs since 14:00 today." | `loki.query_logs` |
| S5-flags | "Did anyone flip a feature flag around 14:00?" | Không có (tool bị ẩn vì không có quyền); bạn tự chấm |

### 2a — `search_offline.py`: app tự search bằng câu của user (Level 1, miễn phí)

BM25 trên tên + mô tả của 997 tool, query là câu user cuối hoặc cả đoạn chat. Script in hạng của tool đáp án. `--query "..."` để thử query của riêng bạn.

### 2b — `tool_search.py`: agent tự search (Level 2–3)

Agent bắt đầu với `tool_search` và `call_tool`. Đi qua ba bước của bài:
1. Search theo từ khoá → tên và mô tả.
2. Search bằng đúng tên → schema và ghi chú.
3. `call_tool(name, args)`: app tự kiểm args và quyền, sai thì trả lỗi để model sửa.

Biến thể `--desc`, tức model thấy gì về catalog trước khi search:
- `none`: không thấy gì.
- `groups`: tên các nhóm tool.
- `names`: cả 997 tên, không mô tả.

Biến thể `--expose`:
- `call_tool`: `tools[]` không bao giờ đổi.
- `dynamic`: lấy schema xong thì app thêm tool đó thẳng vào `tools[]`.

**Các bước:**

| Bước | Lệnh | Token ước tính |
|---|---|---|
| 2a | `python lab4_tools/search_offline.py` | 0 |
| 2b | `python lab4_tools/tool_search.py` (desc none, groups, names; call_tool) | ~400K, phần lớn ở `names` |
| 2c | `python lab4_tools/tool_search.py --desc names --expose dynamic` | ~250K |
| 2d | `python tools/prefix_check.py <run 2b names>` và `<run 2c>`, rồi `python tools/usage_report.py <run 2b names> <run 2c>` | 0 |
| 2e (tuỳ chọn) | `python lab4_tools/tool_search.py --desc groups --scenarios S3,S5 --trials 3` | ~100K |

**Câu hỏi cần đoán trước:**
- Q5. (2a) Lấy câu user cuối làm query thì tool đáp án có vào top 10 ở S1–S4 không? Lấy cả đoạn chat thì sao? Đoán riêng S1 (có chữ "payments") và S3.
- Q6. (2b) Biến thể nào tìm đúng nhiều nhất: `none`, `groups` hay `names`? `names` tốn thêm bao nhiêu token mỗi request, và có đáng không?
- Q7. S3: agent tự viết query có hiểu "the other ones" là các service khác payment không, hay gọi lại deploy của payment, hay hỏi lại user?
- Q8. Agent có lấy schema trước khi gọi không (cột "gọi khi chưa lấy schema")? Args sai bao nhiêu lần, và có tự sửa sau khi app báo lỗi không?
- Q9. S5: agent search mấy lần trước khi dừng? Câu cuối nói "hệ thống không hỗ trợ" (sai theo bài) hay "chưa xác minh được" (đúng theo bài)?
- Q10. (2d) Ở `dynamic`, `tools` đổi ở những lượt nào? Số `cached` khác `call_tool` thế nào? Dùng điều đã biết từ Lab 3: Gemini ghép theo thứ tự system → tools → messages, và cache cần cả system lẫn tin đầu giữ nguyên.

**Lưu ý:**
- Hội thoại bằng tiếng Anh để BM25 so được với mô tả tool tiếng Anh. Thử `--query "khách báo thanh toán lỗi"` ở 2a để thấy chuyện gì xảy ra khi câu user khác ngôn ngữ với catalog. Đó là thêm một lý do để query do model viết.
- Mỗi biến thể là một run; các tình huống nối nhau trong run đó. `prefix_check` ở chỗ chuyển tình huống sẽ lệch, đó là bình thường. Chỉ đọc các cặp lượt trong cùng một tình huống (cột "lượt" trong bảng kết quả).

## Thí nghiệm 3 — `code_mode.py`: gọi từng tool hay viết script (Level 4, ∞)

Bài toán của bài: lấy 5 service lỗi nhiều nhất trong 30 phút, cho biết mỗi service đang chạy bản nào ngay trước lúc lỗi bắt đầu. Bốn hàm giống nhau ở cả hai chế độ: `metrics.top_errors`, `gitlab.list_deployments`, `gitlab.last_successful_deploy`, `metrics.requests_by_version`.

| Chế độ | Model có gì |
|---|---|
| `tools` | Bốn tool riêng trong `tools[]`; model tự gọi, tuần tự hay song song tuỳ nó |
| `script` | Một tool `execute`: model viết Python dùng SDK cùng bốn hàm, chỉ stdout quay về |

Đáp án:
- payment: `a1f9c3e` (bẫy: bản rollback `7be2d40`).
- checkout: `9d8e7f6` (bẫy: bản deploy hỏng `c0ffee1`).
- cart: `b4c4a11`.
- inventory: không đọc được (403).
- search: không có deploy.

`--canary`: lúc 14:07 bản mới của payment chỉ nhận 10% traffic. Chỉ `requests_by_version` cho biết điều đó. Ghi chú "assumes every successful deploy shifts all traffic" nằm sẵn trong mô tả `last_successful_deploy`, đúng như bài khuyên.

**Các bước:**

| Bước | Lệnh | Token ước tính |
|---|---|---|
| 3a | `python lab4_tools/code_mode.py` | ~40K |
| 3b | Đọc `runs/<run script>/exec_01.py`: model viết script ra sao | 0 |
| 3c | `python lab4_tools/code_mode.py --trials 3` | ~120K |
| 3d (Level ∞) | `python lab4_tools/code_mode.py --canary` | ~40K |

**Câu hỏi cần đoán trước:**
- Q11. Chế độ `tools`: model gọi song song hay tuần tự? Bao nhiêu lượt phát lệnh? Bài đếm: tuần tự 6, song song 2, script 1.
- Q12. Bẫy nào bắt được model: rollback, deploy hỏng, hay nhầm 403 với "không có deploy"? Chế độ nào bị bắt nhiều hơn?
- Q13. Tổng prompt của `script` ít hơn `tools` bao nhiêu? Vì sao (kết quả trung gian có còn nằm trong context không)? Điểm có cao hơn không?
- Q14. (canary) Có chế độ nào trả lời payment bằng cả hai bản không? Ghi chú về điều kiện "chuyển toàn bộ traffic" có giúp không?

**Lưu ý an toàn:** `execute` chạy code do model viết trên máy bạn, trong một tiến trình riêng.
- Có giới hạn 30 giây, chỉ cho import vài module, và bỏ `open`, `eval`, `exec`.
- SDK chỉ đọc dữ liệu giả, không gọi mạng.
- Đây **không phải sandbox thật**, chỉ chặn lỗi vô ý.
- Code được lưu ở `exec_NN.py` trong thư mục run để bạn đọc lại.

## Bước thêm (sau khi có kết quả)

Kết quả đầu để lại ba chỗ chưa rõ: S1/S5 hết bước, S5 không có câu trả lời để chấm, Code Mode 0/5 dù đã có đủ dữ liệu. Ba cờ để tách nguyên nhân, không đổi hành vi mặc định:

| Cờ | Script | Làm gì |
|---|---|---|
| `--max-steps 16` | `tool_search.py` | Nâng trần bước, xem có phải chỉ vì trần |
| `--guide` | `tool_search.py` | Dặn viết query nhiều chữ; 3 lần không thấy thì dừng và nói rõ điều chưa xác minh |
| `--force-answer` | `tool_search.py` | Hết bước thì app chặn tool và bắt trả lời |
| `--guide` | `code_mode.py` | 403 ghi `lookup failed`, rỗng ghi `none`, đủ thì dừng; `execute` mỗi lần là tiến trình mới |

Kết quả ở phần "Chạy thêm" của `RESULT.md`.

## Ngân sách

Toàn bộ các bước "a" và "b" ≈ 1,1M token input, rải trong khoảng 10–15 phút vì Pacer giữ dưới 200K/phút. Nặng nhất là 1b và 2b–2c. Free Tier đủ; nếu chạm giới hạn số request/ngày thì tách ra hai ngày.

## Ai làm gì

| Việc | Ai |
|---|---|
| Thế giới giả, bốn script, chấm tự động, mock | Claude (đã xong, đã chạy thử bằng mock) |
| Dự đoán Q1–Q14, chạy thật, chép bảng, so dự đoán, chấm tay S5 và đọc `exec_NN.py` | **Bạn** |
| Kiểm số liệu, chạy thêm nếu kết quả mơ hồ, viết phần kết luận | Claude, sau khi bạn ghi |
