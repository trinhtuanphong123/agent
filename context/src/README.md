# Module 1 — Context: thực hành

Thực hành theo bài *Context in practice*: **kiểm tra (audit) một agent, sắp xếp lại context theo bốn chỗ, rồi tự chứng minh bằng thí nghiệm.** Cách làm là "học bằng cách đo": mỗi lab đều in ra con số để bạn so trước và sau khi sửa.

> Khoá học có sẵn một skill làm audit (`/agents-course:context-audit`, cài từ plugin của khoá). Nên tự làm tay một lần theo các lab dưới đây trước, rồi mới dùng skill, để biết nó đang kiểm tra cái gì.

## Chuẩn bị

Code dùng thư viện chuẩn của Python (không cần `pip install`) và gọi API kiểu OpenAI-compatible, nên chạy được với **OpenRouter** hoặc **Gemini**.

1. Copy `D:\VIN_AI\agent\.env.example` thành `D:\VIN_AI\agent\.env` rồi điền key. File `.env` này dùng chung cho mọi module; `.gitignore` đã chặn nó. Đừng dán key vào chat.
2. Chọn nhà cung cấp bằng `LLM_PROVIDER`:
   - `openrouter` (khuyên dùng): model đặt trong `OPENROUTER_MODEL`, mặc định `anthropic/claude-opus-5.5`. Muốn rẻ hơn khoảng 40 lần thì đổi sang `anthropic/claude-haiku-5.5`. Model Anthropic cho thấy cache rõ nhất: response có cả số token đọc cache lẫn ghi cache, và OpenRouter trả luôn chi phí từng lượt.
   - `gemini`: dùng key Gemini, model trong `GEMINI_MODEL`. Gemini cache ngầm (tự động, không đảm bảo trúng). Endpoint OpenAI-compatible của Google trả `prompt_tokens_details.cached_tokens` **chỉ ở lượt trúng cache**; lượt trượt thì không có trường này (Lab 1 tưởng là không bao giờ trả, tới Lab 2 bước 1 mới thấy). Không trả chi phí. Ngoài số cache, dùng thêm `tools/prefix_check.py` để biết phần đầu request có giữ nguyên không.
   - `mock`: model giả theo kịch bản, miễn phí, không gọi mạng. Dùng để xem đường ống chạy ra sao trước khi tốn tiền.
3. Kiểm tra (chạy trong `context/src`):
   ```
   python llm.py check           # in cấu hình, gửi một lời gọi rất nhỏ
   python llm.py models claude   # liệt kê tên model, lọc theo chữ "claude"
   ```
4. `MAX_RUN_COST_USD` (mặc định 3) chặn chi phí: một lần chạy tự dừng khi tổng `usage.cost` vượt mức này. Chỉ OpenRouter trả `cost`.

## Lộ trình

| Lab | Làm gì | Ai viết code | Trạng thái |
|---|---|---|---|
| 0 | Dụng cụ đo: log payload, chia token 5 phần, bảng cache | Claude dựng sẵn | **Đã có** (`llm.py`, `tools/`) |
| 1 | Chạy một "agent tồi" cố tình đặt sai cả bốn chỗ, rồi audit theo 7 bước | Claude dựng agent; **bạn** audit | **Đã có** agent (`lab1_bad_agent/`) |
| 2 | Sửa agent tồi thành agent đúng bốn chỗ, rồi audit lại | **Bạn** | **Xong** (22/12/2026, xem `lab2_good_agent/RESULT.md`) |
| 3 | Ba thí nghiệm "Prove it to yourself" | Claude dựng khung; **bạn** chạy và ghi kết quả | **Xong** (22/12/2026, xem `lab3_experiments/RESULT.md`) |
| 4 | Agent có 1.000 tool: nhét hết, tự search, gọi qua `call_tool`, Code Mode | Claude dựng khung; **bạn** chạy và ghi kết quả | **Xong** (23/12/2026, xem `lab4_tools/RESULT.md`) |

**Vì sao chia như vậy:** dụng cụ đo và agent tồi chỉ là giàn giáo, không phải thứ cần học, nên Claude dựng sẵn. Phần phải tự tay làm là **audit và sửa** (Lab 1–2). Đó chính là kỹ năng của module này; nếu để Claude sửa hộ thì bạn chỉ đọc lại được lời giải.

### Lab 0 — Dụng cụ đo

Mọi lần gọi model đều đi qua `llm.py`, và nó tự ghi lại, không cần làm gì thêm:

```
runs/<ngày-giờ>-<tên>/
  meta.json               nhà cung cấp, model
  turn_01.request.json    đúng request đã gửi (system, tools, messages)
  turn_01.response.json   đúng response nhận về
  usage.jsonl             mỗi lượt một dòng: prompt, cached, write, output, cost
```

Ba dụng cụ đọc lại các file đó (mặc định là lần chạy mới nhất; truyền tên hoặc đường dẫn run để chọn lần khác):

| Lệnh | Cho biết | Dùng ở bước audit |
|---|---|---|
| `python tools/show_turn.py --turn N [--full]` | System prompt, danh sách tool, từng message kèm kích thước | 1, 3, 4, 5, 6 |
| `python tools/count_sections.py [--turn N \| --all]` | 5 con số: system, tools, history, retrieved, current | 2 |
| `python tools/usage_report.py [runA runB]` | Bảng prompt / cached / write / uncached / hit% / cost qua từng lượt; truyền 2 run để so tổng. In `n/a` khi nhà cung cấp không báo cache | 7, và bảng trước/sau của Lab 2 |
| `python tools/prefix_check.py [--detail N]` | Với mỗi cặp lượt liền nhau: tools/system có đổi không, bao nhiêu message cũ còn nguyên, ký tự khác nhau đầu tiên nằm ở đâu, và phần trăm request lượt trước dùng lại được. Không phụ thuộc nhà cung cấp | 3, 4, 7, và tiêu chí đạt của Lab 2 |

`count_sections.py` lấy **tổng thật** từ `prompt_tokens` trong response, rồi chia cho 5 phần theo tỉ lệ số ký tự. Tổng là số thật; cách chia là ước lượng, vì mỗi model có tokenizer riêng và OpenRouter không có endpoint đếm token miễn phí.

### Lab 1 — Audit một agent tồi (`lab1_bad_agent/`)

`agent.py` là một agent nghiên cứu nhỏ: so sánh 3 vector database theo giá gói Pro, giới hạn gói Free và hybrid search, rồi ghi báo cáo. Tài liệu là trang giả trong `fake_web.py`, sinh tất định, không cần mạng. Có 9 trang, mỗi trang khoảng 22.000 ký tự (~5–6K token). Dữ kiện cần tìm nằm lọt giữa trang, lẫn với các con số gây nhiễu, và có một chỗ trang pricing mâu thuẫn với changelog.

Agent cố tình mắc đủ bốn lỗi trong bài (code không chú thích chỗ nào là lỗi, để bạn tự tìm ra bằng số đo):

1. System prompt chứa `datetime.now()` và tên người dùng, dựng lại ở mỗi lượt.
2. Sau lượt 10 thì bỏ bớt một tool khỏi danh sách.
3. Tool `fetch` trả về nguyên văn cả trang.
4. Mục tiêu chỉ nằm ở tin nhắn đầu tiên.

```
python lab1_bad_agent/agent.py --mock   # chạy thử miễn phí trước
python lab1_bad_agent/agent.py          # chạy thật với nhà cung cấp trong .env
```

**Bạn làm:** đi qua đúng 7 bước audit của bài, điền vào mẫu `lab1_bad_agent/AUDIT.md` (mẫu đã ghi sẵn lệnh cho từng bước):

1. Ghi lại payload của một lượt giữa cuộc hội thoại.
2. Đếm token từng phần và chép ra 5 con số.
3. Khoanh mọi giá trị động trong system prompt.
4. So danh sách tool ở lượt 1 và lượt cuối.
5. Tìm mục lớn nhất trong lịch sử.
6. Tìm xem mục tiêu đang nằm ở đâu.
7. Đọc số token cache (`cached` trong `usage_report.py`, tức `prompt_tokens_details.cached_tokens` của OpenRouter; bài gốc gọi là `cache_read_input_tokens` theo API Anthropic). Nếu nhà cung cấp không báo (`n/a`, như Gemini), dùng `prefix_check.py` để đo phần đầu request bị lệch ở đâu.

Kiểm luôn câu trả lời cuối của agent có đúng không: tự mở trang bằng `python lab1_bad_agent/fake_web.py <url>`.

### Lab 2 — Sửa theo bốn chỗ (`lab2_good_agent/`)

**Bạn tự viết** `lab2_good_agent/agent.py` (copy từ Lab 1 rồi sửa; giữ nguyên `TASK` và `fake_web.py` để so sánh công bằng), theo thứ tự trong bài:

1. Rút system prompt về chỉ những gì đúng ở mọi lần gọi; chuyển giá trị động xuống phần messages.
2. Cố định danh sách tool từ đầu; thay việc bỏ tool bằng chặn lời gọi và trả về chuỗi từ chối.
3. Viết lại `fetch` để ghi nội dung ra disk và chỉ trả về đường dẫn kèm một dòng biên nhận (mẫu `fetch_to_disk` trong trang bài học). Agent sẽ cần thêm một tool đọc từng đoạn file, ví dụ `read_file(path, start, length)` hoặc `grep(path, pattern)`.
4. Cứ 3–5 bước, nối một dòng nhắc mục tiêu vào đuôi.

Chạy lại audit. **Tiêu chí đạt** (chạy cùng nhà cung cấp và cùng model với Lab 1):

| # | Tiêu chí | Đo bằng | Đạt khi |
|---|---|---|---|
| 1 | Phần đầu request giữ nguyên | `prefix_check.py` | Mọi cặp lượt: tools `=`, system `=`, msgs giữ `k/k`, dùng lại `100.0%`, và chỗ lệch nằm ở message mới nối thêm |
| 2 | Kết quả tool gọn | `show_turn.py --turn <lượt cuối>` | Không message `tool` nào dài quá ~8.000 ký tự (~2.000 token) |
| 3 | Tổng token giảm | `usage_report.py lab1-bad lab2` | Tổng `prompt` giảm rõ so với Lab 1 (gợi ý: còn dưới một nửa) |
| 4 | Câu trả lời đúng | so với `fake_web.py` | Đúng cả 9 dữ kiện |
| 5 | Cache thật trúng (chỉ khi nhà cung cấp báo cache) | `usage_report.py` | Cột `cached` > 0 từ lượt 2 trở đi và tăng dần |

Ghi chú:
- **Tiêu chí 1 là điều bạn kiểm soát được; tiêu chí 5 là nhà cung cấp xác nhận lại.** Prefix giữ nguyên là điều kiện cần để được cache. Với Anthropic qua OpenRouter, đạt tiêu chí 1 thì gần như chắc chắn đạt tiêu chí 5. Với Gemini, cache ngầm không đảm bảo trúng, nên tiêu chí 5 có thể không đạt dù đã sửa đúng. Endpoint OpenAI-compatible của Google chỉ báo cache ở lượt trúng, nên lượt thiếu trường được tính là trượt.
- **Đừng xoá `thought_signature`.** Gemini gắn trường `extra_content.google.thought_signature` vào mỗi tool call. Đó là lịch sử do model viết và cần được gửi lại nguyên vẹn khi dùng function calling. Xoá nó để tiết kiệm là sửa lịch sử: model mất mạch suy luận, API có thể trả lỗi, và prefix cũng lệch.
- Tiêu chí 2 dùng ngưỡng ký tự vì `show_turn.py` in ký tự; ~4 ký tự tiếng Anh là 1 token.

Kế hoạch từng bước nằm ở `lab2_good_agent/PLAN.md`: sửa từng chỗ một, mỗi bước một run (`Run("lab2-s1")` … `Run("lab2-s4")`), đo sau mỗi bước. Bảng so sánh: `python tools/usage_report.py lab1-bad lab2-s1 lab2-s2 lab2-s3 lab2-s4` → chép vào `lab2_good_agent/RESULT.md`.

### Lab 3 — Ba thí nghiệm tự chứng minh (`lab3_experiments/`)

| Thí nghiệm | Cách làm | Ghi lại |
|---|---|---|
| `needle.py`: fact bị chôn | Cài một fact bịa ra vào giữa một transcript dài khoảng 30K token rồi hỏi về nó; sau đó chuyển cùng fact đó xuống tin nhắn cuối và hỏi lại | Hai câu trả lời có đúng không |
| `cache_probe.py`: dấu thời gian phá cache | Gửi cùng một request hai lần và đọc cột `cached`; sau đó thêm dấu thời gian vào đầu system prompt và gửi lại | Số token đọc từ cache trước và sau khi thêm dấu thời gian |
| `subagent.py`: tường lửa context | Tóm tắt 50 file, một lần đọc thẳng trong cửa sổ chính, một lần qua subagent (một lời gọi riêng, tự đọc 50 file rồi trả về một trang tóm tắt) | Kích thước context cuối cùng và chất lượng câu trả lời |

Cách chạy (từ `context/src`; thêm `LLM_PROVIDER=mock` phía trước để chạy thử miễn phí):

```
python lab3_experiments/needle.py                     # vị trí 0.5 và last, ~30K token mỗi request
python lab3_experiments/needle.py --trials 3 --distractors 4 --positions 0,0.25,0.5,0.75,1,last
python lab3_experiments/cache_probe.py                # same, ts_start, ts_end, ts_user; mỗi cái 2 lần
python lab3_experiments/cache_probe.py --size 600     # prefix ngắn
python lab3_experiments/subagent.py                   # direct, generic, focused
```

Mỗi script in bảng kết quả, ghi `results.json` vào thư mục run, và tự chấm điểm (đáp án do script sinh ra nên biết trước). Cả ba có `Pacer` giữ tổng token gửi đi dưới 200K mỗi phút cho vừa Gemini Free Tier. Kế hoạch, dự đoán và chỗ ghi kết quả: `lab3_experiments/PLAN.md` và `RESULT.md`.

Lưu ý khi làm:
- **`needle.py`:** model mới có thể trả lời đúng cả hai lần. Bài học đã nói model mới làm phẳng đường cong chữ U nhưng chưa xoá được nó. Nếu vậy, tăng độ dài transcript, thêm vài fact gây nhiễu gần giống fact thật, hoặc thử một model nhỏ hơn. Ghi lại cả kết quả "không thấy hiệu ứng": đó cũng là dữ liệu.
- **`cache_probe.py`:** prefix phải đủ dài thì mới được cache: **512 token** trên Opus 5.5, Sonnet 5.5 và Haiku 5.5; 1.024–4.096 trên model cũ hơn hoặc model nhà khác (OpenAI và Gemini Flash từ 1.024). Nếu ngắn hơn, `cached` luôn bằng 0 dù không có dấu thời gian. Đây chính là câu tự kiểm tra số 4 của Bài 1.

### Lab 4 — Agent có 1.000 tool (`lab4_tools/`)

Theo bài đọc thêm *AI agent của bạn có 1.000 tools. Giờ làm sao?* (CloudThinker). Mỗi level của bài là một thí nghiệm, cùng một sự cố thanh toán (payment lên bản mới 14:02, lỗi từ 14:07, rollback 14:12), trên một catalog giả 1.000 tool (`world.py`).

| Thí nghiệm | Level của bài | Đo gì |
|---|---|---|
| `catalog_size.py tokens` / `choose` | 0: nhét hết vào | Token thật mỗi tool (chỉ tên / tên + mô tả / đủ schema); điểm chọn đúng tool khi có 10 → 500 tool |
| `search_offline.py` | 1: app search bằng câu user | Hạng của tool đáp án khi query là câu user cuối hoặc cả đoạn chat (BM25, miễn phí) |
| `tool_search.py` | 2–3: agent tự search, lấy schema, gọi qua `call_tool` | Tìm đúng không, args sai bao nhiêu, model thấy gì về catalog thì tốt nhất, `call_tool` vs thêm thẳng vào `tools[]` (cache) |
| `code_mode.py` | 4 và ∞: Code Mode, canary | Số lượt model, token, và bẫy rollback / deploy hỏng / 403 khi gọi từng tool so với viết một script |

Cách chạy (từ `context/src`; thêm `LLM_PROVIDER=mock` phía trước để chạy thử miễn phí):

```
python lab4_tools/world.py                         # xem catalog: số tool, số tên chứa "log", "deployment"
python lab4_tools/catalog_size.py tokens
python lab4_tools/catalog_size.py choose
python lab4_tools/search_offline.py
python lab4_tools/tool_search.py
python lab4_tools/tool_search.py --desc names --expose dynamic
python lab4_tools/code_mode.py
python lab4_tools/code_mode.py --canary

# chạy thêm sau khi có kết quả đầu (xem phần "Chạy thêm" trong RESULT.md)
python lab4_tools/tool_search.py --scenarios S1,S5 --guide          # luật dừng trong system prompt
python lab4_tools/tool_search.py --scenarios S5 --force-answer      # hết bước thì bắt trả lời
python lab4_tools/code_mode.py --guide --trials 2                   # 403 = lookup failed, rỗng = none, đủ thì dừng
```

Kế hoạch, câu hỏi dự đoán Q1–Q14 và ngân sách token: `lab4_tools/PLAN.md`. Chỗ ghi kết quả: `lab4_tools/RESULT.md`.

Lưu ý:
- Tool search có sẵn của nhà cung cấp (như `defer_loading` của API Anthropic) không dùng được qua endpoint OpenAI-compatible của Gemini. Lab tự làm phần đó trong app: `tool_search` + `call_tool`, đúng cách đầu tiên trong ba cách bài kể ("app của bạn chạy phần search").
- `code_mode.py` chạy code do model viết, trong một tiến trình riêng: giới hạn 30 giây, chỉ cho import vài module, bỏ `open`/`eval`/`exec`, SDK chỉ đọc dữ liệu giả. **Không phải sandbox thật.** Code được lưu ở `runs/<run>/exec_NN.py`.

## Ước tính chi phí

Đo từ lần chạy thử bằng model giả: Lab 1 có khoảng 12 lượt, tổng khoảng **320K token input** (vì cả 9 trang cứ nằm lại trong lịch sử và bị gửi lại ở mọi lượt). Ước tính thô, chưa tính token output và suy nghĩ của model:

| | `anthropic/claude-opus-5.5` | `anthropic/claude-haiku-5.5` |
|---|---|---|
| Lab 0 (`llm.py check`) | dưới $0.01 | gần như 0 |
| Lab 1 (một lần chạy) | khoảng $1.3–2 | khoảng $0.03–0.05 |
| Lab 2 (một lần chạy, nếu sửa đúng) | dưới $0.5 | dưới $0.02 |
| Lab 3 (cả ba thí nghiệm) | khoảng $1–2 | dưới $0.1 |

`MAX_RUN_COST_USD=3` trong `.env` sẽ dừng một lần chạy nếu vượt mức.

## Cập nhật so với bài gốc (tháng 12/2026)

Bài gốc viết năm 2025, theo API Anthropic. Đối chiếu khi đo:

- **Giá đọc cache:** bài ghi 0.1× cho phần lớn model. Trên Opus 5.5 hiện là **0.05×** ($0.20 so với $4 mỗi triệu token), nên một lần trượt cache tốn tương đối còn nhiều hơn.
- **Độ dài tối thiểu để cache:** trên các model Claude mới nhất là **512 token**. Mức 4.096 chỉ còn ở vài model cũ (Opus 4.6, Opus 4.5, Haiku 4.5).
- **Đi qua OpenRouter:** `llm.py` bật cache tự động của Anthropic (`cache_control` ở cấp request) và gửi `session_id` để mọi lượt của một lần chạy đi tới cùng một nhà cung cấp phía sau; nếu không, cache có thể trượt chỉ vì request bị định tuyến sang máy khác. Model OpenAI, Gemini, DeepSeek thì tự cache, không cần cấu hình.
- **Tên trường:** API Anthropic gọi là `cache_read_input_tokens` / `cache_creation_input_tokens`; OpenRouter gọi là `prompt_tokens_details.cached_tokens` / `cache_write_tokens`, và `prompt_tokens` của OpenRouter đã gồm cả hai.
- **Giá trị động giữa cuộc hội thoại:** cách chắc chắn nhất là đưa vào một lượt user. API Anthropic gọi trực tiếp còn nhận tin nhắn `{"role": "system", ...}` chèn giữa mảng `messages` mà không phá cache, nhưng qua OpenRouter chưa chắc được giữ nguyên như vậy.
- **Dòng nhắc mục tiêu ở đuôi:** nối thêm vào sau kết quả tool, và **không xoá** các bản nhắc cũ. Xoá đi là sửa lịch sử, và việc đó cũng phá cache.
- **Thêm/bớt tool giữa chừng:** API Anthropic đã có cơ chế beta làm việc này mà không phá cache. Quy tắc "chặn, đừng bỏ" của bài vẫn là mặc định đơn giản và an toàn nhất, và là cách duy nhất chắc chắn qua OpenRouter.
