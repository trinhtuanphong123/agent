# Module 3 — Gate: thực hành

Làm theo `huong-dan-lab.md` ở gốc repo. Bài gốc cho phần này là *Gate practice*; code của bài nằm nguyên văn trong `bai_goc/`, không sửa ở đó.

**Trạng thái:** đã có trang lý thuyết, kế hoạch và đủ dữ liệu B + C (người học gắn nhãn xong B ngày 24/12/2026); xong bước 1 — Phá (24/12/2026, `pha/`, trang `noi-dung/lab/lab1.html`). xong bước 2 — Xây (24/12/2026, `xay/`, trang `lab2.html`), bước 3 — Đo (24/12/2026, `do/`, trang `lab3.html`). Bước 4 đã viết mục "Gate" trong `mang-di.md` ở gốc repo. **Việc kế tiếp:** người học trả lời 5 câu khép module (đã hỏi trong chat). Sau đó sang Module 4 (harness).

**Câu hỏi lớn:** 200 nhãn và 30 phút có cho ra một gate dùng được không, và ngưỡng 0,85 của bài có làm đúng việc của nó không?

## Các ý cần kiểm

Cột "Đã biết" là tra nguồn (24/12/2026) hoặc thử nhanh, chưa phải kết quả lab.

| # | Ý trong bài | Loại | Đã biết | Kiểm ở | Kết luận |
|---|---|---|---|---|---|
| 1 | Bắt đầu với ngưỡng 0,85; dải trên cùng phải gần như không sai | So sánh | Thử nhanh: với 200 nhãn, ngưỡng này gần như không cho gì qua (xem dưới) | Bước 2 | Đo ra khác: 200 nhãn Enron, 200/200 lần rút không cho gì qua; dải trên cùng đúng là gần như không sai nhưng rỗng. Chọn theo giá thì 78% đi nhanh, sai 1,25% |
| 2 | Confidence 0,9 không có nghĩa là đúng 90% | So sánh | Jev trên phishing: nói 92,1%, đúng 60,6%. Classifier ở đây có vẻ lệch theo chiều ngược lại, nói non | Bước 2 | Đúng: nói 0,64 thì đúng 99,6% (Enron, 200 nhãn). 50 nhãn đủ để sửa bằng temperature trên classifier này; chưa kiểm trên Jev |
| 3 | Confidence ít nhất cũng là thứ hạng | So sánh | Jev trên phishing: từ 0,70 tới 0,95 độ đúng không tăng | Bước 2 | Đúng với classifier trên cả hai bộ, mọi cỡ nhãn. Jev trên phishing là ngoại lệ đã biết |
| 4 | Ngưỡng là quyết định về giá, mỗi nhãn một giá | Thiết kế | Code của bài dùng một ngưỡng chung cho cả `file` và `act` | Bước 2 | Đúng có điều kiện: tách ngưỡng có lợi khi giá lệch (691 xuống 556), gần như không khi giá bằng nhau |
| 5 | Không chắc thì đẩy lên (fail closed) | Cơ chế | | Bước 1 | Đúng có điều kiện: đúng với nhãn lạ và email khó cùng nguồn; với email lạ thì không, vì TF-IDF bỏ từ lạ mà không hạ confidence |
| 6 | Trên việc cố định đã có nhãn, thứ xịn hơn thường không thắng baseline | So sánh | Email 18.514 cái: hoà với Jev, nhưng cần khoảng 10.000 nhãn | Bước 3a | Đúng có điều kiện: SMS thì 200 nhãn đã thắng Gemini 3.5 Flash-Lite (95,3% và 92,6%); Enron thì 3.000 nhãn mới gần ngang (97,3% và 97,9%); ba nhãn B thì model hơn (80,7% và 76,0%) |
| 7 | Dữ liệu đổi thì classifier hỏng | So sánh | jev-test: học Enron, chấm SMS thì gần như đoán mò | Bước 3a | Đúng: Enron sang SMS đúng 20%, AUC 0,68. Sàn từ quen của bước 2 không chặn được |
| 8 | Học lại hằng tuần từ những cái đã đẩy lên là "nhãn miễn phí" | So sánh | Nghi ngờ: cái sai đã đi đường nhanh không bao giờ quay lại làm nhãn | Bước 3b | Đúng có điều kiện: nhãn đúng thì cách này tốt nhất hoặc ngang tốt nhất, nghi ngờ bị bác. Nhãn do model gắn thì Enron vẫn lợi, SMS tệ hơn không học lại vì lỗi model dồn một phía |

**Không kiểm:** các ý riêng về Jev (tách câu hỏi, tốc độ, giá) vì chưa có key; độ đúng 99,9% vì cần khoảng 3.000 ví dụ không sai; chạy bóng một tuần vì không có dòng dữ liệu sống.

### Thử nhanh ngày 24/12/2026

Cấu hình của `bai_goc/train_gate.py`, lấy ngẫu nhiên 200 nhãn, chia 150/50, lặp 200 lần. Chỉ để biết kế hoạch có khả thi không; bước 2 phải làm lại đàng hoàng.

| Dữ liệu (jev-test, 2 nhãn) | Độ đúng, trung vị | Số lần không cái nào đạt 0,85 |
|---|---|---|
| SMS spam | 96% | 88,5% |
| Email Enron | 96% | 100% |

Classifier đúng 96% mà hầu như không bao giờ dám nói 0,85. Khi đó gate an toàn nhưng vô dụng: mọi thứ vẫn lên model lớn.

## Dữ liệu — đã chọn B + C

Hai yêu cầu kéo về hai phía. Bài đòi 200 ví dụ thật từ dòng của chính mình, với ba nhãn `file`, `act`, `judge`. Nhưng 200 nhãn chỉ để ra 50 ví dụ chấm: dải trên cùng có 20 cái không sai cái nào thì tỉ lệ sai thật vẫn có thể tới khoảng 15% (quy tắc 3/n). Muốn kết luận về ngưỡng thì cần bộ lớn.

| | Nguồn | Được | Mất |
|---|---|---|---|
| A | 200 email mới nhất của người học | Đúng bài nhất, có thứ tự thời gian | Người học xuất file và gắn nhãn (khoảng 15 phút theo bài); nội dung riêng tư, gửi cho Gemini hay không phải hỏi riêng; ít ví dụ |
| B | 200 email công việc của Enron, người học gắn ba nhãn | Email thật, công khai, gửi cho Gemini được | Vẫn phải gắn nhãn; email khoảng năm 2001, lạ với mình; ít ví dụ |
| C | SMS spam (5.574) và Enron spam (5.800), nhãn có sẵn | Đủ lớn để đếm từng dải; có sẵn điểm của Jev trên 2.000 tin để so, $0 | Chỉ hai nhãn, không có `judge`; hai bộ này dễ |
| D | Cảnh báo của `loop/src/triage/` | Đúng dự án xuyên suốt | Chỉ có 40 ca, do Claude viết; sinh thêm thì classifier học ra khuôn câu của mình, tức tự chứng minh điều mình đặt |

**Đã chọn:** C làm bộ đo chính, B làm bộ ba nhãn nhỏ để thấy `judge` hoạt động. `python tai_du_lieu.py` dựng lại cả hai vào `du_lieu/`, không ghi đè file nhãn đã có.

- **C** (`du_lieu/c/`): SMS 5.574 tin; Enron 4.800 học và 1.000 chấm; điểm Jev của 1.000 tin mỗi bộ. Lấy từ jev-test.
- **B** (`du_lieu/enron_can_gan_nhan.xlsx`): 250 trong 1.120 email ở hộp thư đến của Rick Buy, giám đốc quản trị rủi ro Enron, 3/2001 đến 1/2002, lấy cách đều theo thời gian. Lấy một hộp thư vì `act` chỉ có nghĩa khi biết ai nhận. Nguồn: `corbt/enron-emails` trên Hugging Face. `text` là tiêu đề cộng 600 ký tự đầu, đã bỏ các dòng From/To của thư chuyển tiếp. Quy ước gắn nhãn nằm ở sheet `huong_dan`; đọc cả dòng "Quy ước riêng" người học ghi thêm. Khi dùng, bỏ dòng có `bo_di = x`.

  Nhãn đã gắn: 249 email (bỏ 1 email chỉ có ảnh): `file` 180, `judge` 36, `act` 33. `python chuyen_nhan.py` đổi sang `du_lieu/b/labels.csv`, dạng bài gốc cần. Đã soát: chữ gốc còn nguyên, quy ước lịch họp và duyệt được giữ khá đều. Không sửa nhãn nữa, kể cả khi gate sai. Ba điều phải nhớ khi đo:
  - Luôn đoán `file` đã đúng 72%, nên độ đúng chung không nói lên gì; xem từng nhãn.
  - Chia 75/25 thì phần chấm chỉ có khoảng 8 `act` và 9 `judge`. Dùng cross-validation lặp lại, và chỉ kết luận về ngưỡng trên C.
  - Nhiều `act` là thư hỏi có dự họp không, nên gate có thể chỉ học ra "họp + xác nhận". Xem riêng các `act` khác.

`lay_email.py` (lấy từ hộp thư Gmail của mình) giữ lại cho lúc muốn thử trên email thật.

Luật gắn nhãn của bài: gắn theo nó là gì, không theo mong muốn; lưỡng lự thì chọn `judge`; không thêm nhãn giữa chừng. Claude không tự gắn nhãn thay, vì khi đó gate chỉ học bắt chước model.

## Bước 1 — Phá (`pha/`, $0)

Chạy nguyên văn code của bài, rồi đưa cho `route()` những thứ nó không ngờ.

| Thử | Để xem điều gì |
|---|---|
| Chuỗi rỗng, tiếng Việt, toàn từ chưa từng gặp | Có thật sự đẩy lên không |
| Câu lạ có lẫn một từ rất quen của nhãn `file` | Một từ có kéo được cả câu đi đường nhanh không |
| Hoá đơn sắp quá hạn nhưng viết như bản tin | Sai mà vẫn tự tin |
| `labels.csv` ba dòng của bài; nhãn quá ít; ô `text` trống | Hỏng ồn ào hay hỏng lặng lẽ |
| Hai bản gần giống nhau rơi vào cả phần học và phần chấm | Điểm có bị đẹp giả không |

**Mời bạn phá:** viết một email gấp mà gate vẫn xếp vào `file`.

**Xong khi:** mỗi lỗ hổng có một ca tái hiện, và biết ý 5 đúng tới đâu.

## Bước 2 — Xây một gate dùng được (`xay/`, $0)

Trả lời câu hỏi lớn. Tách ba phần: học, chọn ngưỡng, chấm. Phần chấm không được nhìn khi sửa.

1. Bản đầu: đúng cấu hình và ngưỡng của bài. Lặp với nhiều lần lấy mẫu, ở 200, 500, 1.000 và 4.000 nhãn. Ghi độ đúng, tỉ lệ đi đường nhanh, tỉ lệ sai trên đường nhanh.
2. Đếm từng dải confidence (ý 2, 3), kèm số ví dụ và cận trên của tỉ lệ sai. Chạy lại ở 0,7, 0,85 và 0,95 như bài dặn.
3. Sửa tối đa ba lần, mỗi lần một thứ, chỉ khi lỗi đã hiện ra. Hướng dự kiến: ngưỡng chọn theo dải thay vì số cố định; một temperature học từ 50 nhãn (kiểm luôn câu "50 nhãn là đỡ", trên classifier chứ không phải Jev); ngưỡng riêng cho từng nhãn theo giá (ý 4).

**Xong khi:** nói được 200 nhãn mua được bao nhiêu phần trăm đường nhanh, với tỉ lệ sai nào, và con số đó dao động bao nhiêu giữa các lần lấy mẫu.

## Bước 3 — Đo hai ý (`do/`)

**3a. Baseline với thứ xịn hơn (ý 6, 7).** Trên cùng các tin chấm, so classifier ở nhiều cỡ nhãn với model trong `.env` trả lời một từ, và với điểm Jev có sẵn. Chạy hai lần: cùng nguồn, rồi đổi nguồn (học Enron, chấm SMS và ngược lại). Khi đổi nguồn, xem thêm classifier có tự hạ confidence không. Đây là phần duy nhất gọi model. Thử 20 tin trước để ước tính tiền, quá `MAX_RUN_COST_USD` thì hỏi.

**3b. Học lại hằng tuần (ý 8).** Phát dữ liệu theo từng đợt. So ba cách lấy nhãn mới với số nhãn bằng nhau: chỉ những cái bị đẩy lên (cách của bài), lấy ngẫu nhiên, và phần lớn bị đẩy lên cộng một ít ngẫu nhiên từ đường nhanh. Nhãn lấy từ đáp án có sẵn, tức giả định model lớn luôn đúng. $0.

## Bước 4 — Mang đi

Viết mục "Gate" trong `mang-di.md`. Trang lab viết ngay khi xong từng bước: `noi-dung/lab/lab1.html` cho Phá, `lab2.html` cho Xây, `lab3.html` cho Đo.

## Ghi chú kỹ thuật

- Code của bài cần `scikit-learn`, `pandas`, `joblib`. `python` của máy đã có đủ, không phải cài.
- `train_gate.py` đọc và ghi file ở thư mục đang đứng. Chạy trong thư mục của bước, đừng chạy trong `bai_goc/`.
- Gọi model qua `context/src/llm.py`, kết quả ghi vào `context/src/runs/` với tên bắt đầu bằng `m3-`.
- Dữ liệu tải về hoặc email thật để trong `du_lieu/`, đã chặn commit.
- Mỗi script nên xong trong khoảng một phút; các lần lấy mẫu độc lập thì chạy song song.
- jev-test: `github.com/pniessen/jev-test`. Điểm Jev nằm ở `jev_generic_sms.jsonl` và `jev_generic_enron.jsonl`, mỗi file 1.000 tin.

## Để sau

- Người học gắn lại 30 email B sau vài ngày mà không nhìn nhãn cũ: mức tự khớp với mình là trần thực tế của gate.
- Đo Jev thật: cần key của TypeSafe và người học đồng ý.
- Đặt gate trước loop xử lý cảnh báo, khi có nguồn cảnh báo không do mình viết.
- Skill `/agents-course:gate-check` của khoá: gọi Claude, nên hỏi trước.
