# Hướng dẫn làm lab

Áp dụng cho mọi module. File này nói **thực hành cái gì, tới đâu là đủ**. Cách viết bài sau khi xong lab nằm ở `huong-dan-viet.md` mục 8.

Lab trả lời những gì đọc bài không trả lời được: ý này có thật như vậy không, nó hỏng ra sao, và mang sang việc khác thế nào. Bắt đầu từ các ý trong bài, không bắt đầu từ "nên code cái gì".

## 1. Lập bảng ý chính

Đọc trang lý thuyết của module, ghi ra 5–8 ý mà nếu sai thì cách làm của mình sẽ khác. Xếp mỗi ý vào một loại:

| Loại ý | Ví dụ | Thực hành |
|---|---|---|
| Định nghĩa | Workflow là gì | Không cần lab, phần tự kiểm tra là đủ |
| Cơ chế: "nếu A thì B" | Lặp y hệt thì thoát ở lượt 2 | **Phá**: chạy bằng model giả, $0 |
| So sánh: "X tốt hơn, rẻ hơn Y" | Model tự chấm kém hơn checker ngoài | **Đo**: model thật, chỉ đổi một thứ |
| Lời khuyên thiết kế | Lọc trước, loop ngắn, rồi fallback | **Xây**: làm bản nhỏ, xem hỏng ở đâu, sửa |

Bảng này nằm đầu `src/README.md` của module, có cột "Kết luận" điền dần.

Ý nào không kiểm được bằng những gì mình có thì ghi "chưa kiểm" và lý do. Không dựng thí nghiệm cho có.

## 2. Bốn bước

Module không có ý hợp với bước nào thì bỏ bước đó.

**Phá.** Chạy ví dụ của bài đúng như nó được viết, rồi đổi từng thứ để làm nó hỏng. Dùng model giả nên miễn phí và lần nào cũng ra như nhau. Kết quả là danh sách lỗ hổng, đầu vào cho bước sau.

**Xây.** Đưa ý tưởng vào bài toán gần thật với model thật. Có **một câu hỏi lớn**. Chạy bản đầu gần như nguyên xi của bài, xem nó hỏng thế nào, rồi sửa mỗi lần một thứ. Tối đa ba lần sửa; lần sửa nào cũng phải xuất phát từ một lỗi đã thấy, không phải từ danh sách tính năng.

**Đo.** Chọn một hoặc hai ý so sánh quan trọng nhất hay đáng ngờ nhất. Mỗi phép đo chỉ đổi một thứ.

**Mang đi.** Thêm một mục vào `mang-di.md` ở gốc repo, dưới 15 dòng: dấu hiệu nhận ra vấn đề, cách làm, cách kiểm xem có hiệu quả không, khi nào không dùng. Viết sao cho đưa riêng mục đó cho AI ở một dự án khác thì nó làm theo được. Chỉ ghi điều lab đã cho thấy, hoặc ghi rõ là chưa kiểm.

## 3. Thế nào là đủ

Dừng khi có cả ba:

- Mỗi ý trong bảng đã có kết luận: đúng, đúng có điều kiện, đo ra khác, hoặc chưa kiểm.
- Đã thấy nó hỏng ít nhất một lần, và giải thích được vì sao.
- Nói được khi nào **không** nên dùng.

Làm thêm chỉ khi kết quả đang mập mờ và một lần chạy nữa có thể đổi kết luận. Ý hay nhưng ngoài ba điều trên thì ghi vào mục "Để sau" trong README.

## 4. Đo cho đáng tin

- **Đáp án biết trước.** Dữ liệu giả sinh tất định, có đáp án. Đáp án không bao giờ lọt vào agent hay checker.
- **Tách lô.** Sửa agent dựa trên "lô sửa". Con số để kết luận lấy từ "lô chấm" chưa từng nhìn khi sửa.
- **So theo cặp.** Hai cách làm chạy trên cùng các ca. So được trên cùng một bộ kết quả thì càng tốt, vì bớt dao động và đỡ tốn.
- **Ghi số ca, không chỉ phần trăm.** "Sai 3 trên 12 ca, chạy 3 lần" chứ không phải "sai 25%". Ít mẫu thì nói là ít mẫu.
- **Không tự chứng minh điều mình tự đặt.** Tỉ lệ nào do mình chọn khi dựng dữ liệu giả thì không phải kết quả đo.
- **"Không thấy khác biệt" cũng là kết quả**, và khác với "chứng minh là không khác".
- Kiểm dụng cụ đo trước khi tin nó. Không có dữ liệu thì in "không có", không in 0.

## 5. Ai làm gì

Claude thiết kế, viết code, chạy và viết kết luận. Trước mỗi lần chạy thật, Claude ghi dự đoán vào `RESULT.md`.

Người học được mời làm hai việc nhỏ, không bắt buộc và Claude không dừng lại chờ:

- **Đoán một câu** trước khi xem kết quả. Vì vậy khi báo kết quả, nêu câu hỏi trước, số sau.
- **Tự phá một chỗ.** Claude chỉ ra chỗ đáng thử và lệnh chạy, không nói trước chuyện gì sẽ xảy ra.

Chọn model, chi phí và phạm vi chạy lệnh: theo `CLAUDE.md`.

## 6. Dự án xuyên suốt

Từ Module 2, các lab dùng chung một **hệ xử lý cảnh báo**: nhận cảnh báo, tìm nguyên nhân, đề xuất bước tiếp theo. Phần lõi nằm ở `loop/src/triage/`, dữ liệu và tool giả cũng ở đó. Module sau import và thêm phần của mình, không copy.

Dự kiến, xem lại khi đọc tới từng module:

| Module | Thêm gì vào hệ |
|---|---|
| Loop | Bộ lọc, vòng lặp có phanh, fallback |
| Gate | Lớp quyết định rẻ đứng trước loop: luật, rồi classifier, không chắc thì đẩy lên model |
| Harness | Chạy dài, giữ trạng thái, tiếp tục sau khi đứt |
| Evals | Bộ ca kiểm và cách chấm có hệ thống |
| Production | Theo dõi khi chạy lâu, phát hiện chất lượng đi xuống |

Nếu bài của module không hợp với hệ này thì dùng ví dụ riêng, đừng ép.

## 7. File và phiên

```
<module>/src/
  README.md        bảng ý chính, kế hoạch từng bước, trạng thái, "Để sau"
  <buoc>/          code, PLAN.md (lựa chọn và lý do), RESULT.md
```

`RESULT.md` của mỗi lần chạy: câu hỏi → dự đoán → số đo → lệch ở đâu → vì sao, và đó là giả thuyết hay đã có số chứng minh.

`RESULT.md` là ghi chép để Claude và phiên sau tra lại. Người học đọc trang HTML, không phải đọc file này.

Mỗi bước Phá, Xây, Đo là một phiên, và chỉ tính là xong khi có đủ:

1. Code chạy được và `RESULT.md`.
2. Trang `noi-dung/lab/lab<N>.html` kể lại bước đó theo `huong-dan-viet.md` mục 8, có link từ trang lý thuyết. Bước quá nhỏ, không đủ thành một câu chuyện, thì gộp vào trang của bước sau và nói rõ.
3. Trạng thái và việc kế tiếp trong `src/README.md`.
4. Lời báo trong chat, bằng lời thường: câu hỏi là gì, thấy gì, điều đó đổi cách làm thế nào, và chỗ nào còn chưa chắc. Kèm đường dẫn trang để đọc.

Bước Mang đi chỉ thêm một mục vào `mang-di.md`, không cần trang riêng.

## 8. Một module đi qua những phiên nào

Các câu dưới đây để người học chép và dùng. Thay phần trong ngoặc.

| Phiên | Câu để gõ |
|---|---|
| Lý thuyết | Viết trang lý thuyết cho module [tên] từ bài gốc dưới đây: [dán bài] |
| Kế hoạch lab | Lập kế hoạch lab cho module [tên] từ bài thực hành dưới đây. Chưa code. Nói ngắn gọn sẽ kiểm ý nào và vì sao: [dán bài] |
| Từng bước lab | Làm bước kế tiếp của module [tên] theo `src/README.md`, viết luôn trang để mình đọc |
| Khép lại | Khép lại module [tên]: viết mục trong `mang-di.md`, rồi hỏi mình 5 câu để xem mình đã nắm chưa |
