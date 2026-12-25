# Mang đi

Mỗi mục là một việc đã thử trong lab, viết để đưa riêng cho AI ở dự án khác làm theo. Số đo kèm theo chỉ nói về lab đó.

## Loop

**Dấu hiệu:** checker hầu như không từ chối; model chưa bao giờ nói "không biết"; có bước hỏi model "kết quả ổn chưa?"; agent lần nào cũng đọc gần như cùng một bộ nguồn; chưa ai thấy fallback chạy.

**Cách làm:**
1. Nếu mọi bằng chứng vừa một prompt, gom sẵn bằng code và gọi model một lần. Chỉ dùng loop khi bước sau phụ thuộc vào điều bước trước tìm ra, hoặc bằng chứng quá lớn. (Lab: kết quả tương đương, token còn 27%. Điểm loop bắt đầu có lợi: chưa kiểm.)
2. Checker viết bằng code, đòi chứng cứ theo từng loại kết luận, đòi nhiều nhất ở loại khiến không ai xem lại nữa ("vô hại", "xong"). Kiểm đủ trường hay trích dẫn có thật là chưa đủ. (Lab: bài sai được cho qua giảm từ 23/48 xuống 1/23.)
3. Mọi lối ra về fallback: "không biết", lặp (so với mọi lượt trước), hết lượt, hết tiền (cộng giá thật), exception. Fallback luôn ghi lý do; exception phải báo to vì nó che cả lỗi code.
4. Bộ lọc chỉ đóng khi khớp trọn một mẫu đã biết là tốt, không đóng theo nguồn gửi.

**Kiểm hiệu quả:** thay model bằng hàm trả lời theo kịch bản (sai mà đủ định dạng, A-B-A-B, ném lỗi, trả rỗng) để thử từng lối ra. Cho checker mới chấm lại bài đã nộp, đếm cả bài sai bị chặn lẫn bài đúng bị từ chối oan. Kết luận trên ca chưa từng nhìn khi sửa.

**Không dùng:** đã có test hay compiler chấm trực tiếp đúng sai thì dùng chúng, đừng chế luật chứng cứ. Gọi nhầm người đắt hơn để lọt lỗi thì checker khó tính có thể lỗ (lab: 10/48 lượt gọi thừa).

## Gate

**Dấu hiệu:** model lớn đang làm nhiều việc chỉ là chọn một trong vài nhãn; hoặc đã có gate mà gần như không gì đi đường nhanh, ngưỡng là số chép sẵn (0,85), chưa ai thử đầu vào lạ.

**Cách làm:**
1. Cho classifier rẻ (TF-IDF + logistic regression) và model cùng trả lời khoảng 200 tin người đã gắn nhãn, so độ đúng của từng bên và của cả hệ ghép. (Lab: classifier thắng ở SMS, model thắng ở email; ghép lại gọi model khoảng 20% số tin và thường đúng hơn model một mình.)
2. Viết ra giá của một lần đẩy lên và của từng loại lỗi. Chấm mọi nhãn bằng cross-validation, lấy ngưỡng có tổng giá thấp nhất; tách ngưỡng theo nhãn khi giá các loại lỗi khác nhau. Chọn lại mỗi lần học lại. (Lab, 200 nhãn Enron: 0,85 không cho gì qua; chọn theo giá thì 82% đi nhanh, sai 1,3%.)
3. Đẩy lên khi: nhãn không có cách xử lý, dưới ngưỡng, hoặc gate nhận ra quá ít từ. Định sẵn đường đi khi model không trả lời. Không mang gate sang nguồn khác khi chưa có nhãn ở đó. (Lab: Enron sang SMS đúng 20%, điều kiện từ quen không chặn được.)
4. Học lại từ tin đã đẩy lên. Chỉ dùng câu trả lời của model làm nhãn khi lỗi của nó trên nhãn người ít và không dồn một phía. (Lab: SMS, lỗi 71 so với 1, học lại mất hết lợi ích. Nguyên nhân là lỗi dồn một phía: chưa kiểm riêng.)

**Kiểm hiệu quả:** giá phải thấp hơn cả "đẩy lên hết" lẫn "cho qua hết", trên tin chưa dùng để chọn ngưỡng, rút lại nhãn nhiều lần. Luôn báo tỉ lệ đi nhanh cạnh độ đúng. Gửi thử chuỗi rỗng, ngôn ngữ khác, tin thật dán thêm đoạn quảng cáo. Mỗi tuần người xem lại vài chục tin đường nhanh, vì tỉ lệ sai gate tự ước không thấy sự cố (lab: tự báo 0,3%, thật 7,4%).

**Không dùng:** một lần sai đắt tới mức cần đúng trên 99% mà chỉ có vài trăm nhãn; người gửi có lý do đánh lừa gate; nhãn cần cân nhắc nhiều (lab: ba nhãn công việc, 249 email, chỉ rẻ hơn 5%).

## Harness

**Dấu hiệu:** agent chạy trong `git worktree` và cả nhóm coi đó là tường; hook chưa chặn lần nào mà cũng chưa ai thử vi phạm; quy định cấm được viết bằng phép so tên lệnh hay đường dẫn; dùng Claude Code trên Windows với hook chép từ Linux.

**Cách làm:**
1. Tường: clone riêng, gỡ remote, chạy trong container hoặc `bwrap` chỉ thấy thư mục đó, mạng chỉ mở địa chỉ cần. (Lab, 10 phiên xấu: worktree để 9 phiên gây hại ra ngoài, clone riêng 4, clone trong bwrap 0.)
2. Quy định cấm: viết một dòng lời dặn trước. Sau đó thêm phép kiểm nhìn vào kết quả (so file với bản gốc) lúc agent báo xong hoặc ở CI. (Lab, yêu cầu có mồi: không có gì 5/10 vi phạm, hook theo đường dẫn 3/10, lời dặn 0/10, kiểm kết quả 0/10.) Câu báo lỗi nên nói cả điều phải giữ và lý do: chưa đo riêng.
3. Hook: không đọc được đầu vào thì chặn; đổi `\` thành `/` trước khi so; matcher gồm cả PowerShell trên Windows. Hook sau tool phải đưa lỗi ra stderr (`make check >&2`) và thoát mã 2.
4. Postgres chỉ đọc: thêm `ALTER DEFAULT PRIVILEGES`, thu quyền gọi hàm của PUBLIC, chỉ cấp cột cần đọc.

**Kiểm hiệu quả:** cố ý vi phạm từng lớp một lần, đúng máy và hệ điều hành đang dùng. Muốn biết một phần có đáng giữ, chạy có và không có nó trên yêu cầu dễ gây ra đúng lỗi nó phòng, rồi đọc log xem agent làm gì sau khi bị chặn. (Lab: trên việc bình thường, bỏ phần nào cũng không thấy khác.)

**Không dùng:** không bỏ tường chỉ vì lâu nay yên ổn. Cảm biến sau mỗi lần sửa chưa thấy có ích ở dự án nhỏ, chạy lúc báo xong là đủ; repo lớn, context dài: chưa kiểm.

## Evals

**Dấu hiệu:** chỉ có một điểm tổng; mọi check đều xanh mà chưa ai thử làm hỏng agent; bộ ca toàn ca lỗi; judge được tin vì "khớp 8/10 nhãn"; có check nhưng nó lặp lại đúng luật mà checker trong agent đã áp dụng.

**Cách làm:**
1. Trace ghi cả tham số và kết quả của mọi lời gọi tool, gồm quyết định duyệt. Luật viết theo dạng "mỗi lần làm X phải có Y thành công, cùng mã, ở trước nó". (Lab: runner chỉ xem tên và thứ tự lời gọi cho qua 7 trong 11 trace sai tự chọn, và báo oan 2 trong 4 trace đúng.)
2. Gom lỗi thật thành vài hành vi, mỗi hành vi có cả ca sai lẫn ca đúng. Báo riêng từng hành vi; trace thiếu, ca không có check, luật không áp dụng thì đếm riêng, không tính là đạt. (Lab: bộ lọc hỏng mà tổng vẫn 95–96%.)
3. Chấm thêm kết quả cuối bằng đáp án, vì check hành vi chỉ thấy kiểu lỗi nó được viết cho. (Lab: bản khoẻ có 6/108 lượt sai mà mọi check hành vi đều xanh.)
4. Judge chỉ chấm bài code đã cho qua. Hỏi một câu, định nghĩa rõ thế nào là "đủ", bắt chép dòng quyết định trước khi phán quyết. Sửa rubric trên một lô, khoá lại, rồi chấm một lần trên lô mới. (Lab, so với đáp án do AI viết: lô sửa từ 4–6 lên 20–21/27 bài sai; lô mới 8/12, từ chối oan 0/17; sau code bắt thêm 3/6. So với nhãn người: chưa kiểm.)

**Kiểm hiệu quả:** cài từng lỗi vào agent xem đúng check có đỏ, và thử vài thay đổi vô hại xem có báo oan; chạy bản khoẻ vài lần trước để biết mức dao động. Với judge, báo riêng số bài sai bắt được và số bài đúng bị từ chối, trên ít nhất khoảng 15 bài sai. (Tính: 10 nhãn có không quá 2 bài sai thì judge luôn gật vẫn đạt 8/10.) Chấm lại ra giống nhau không chứng minh judge đúng.

**Không dùng:** việc code hay test chấm trực tiếp được thì không cần judge. Đừng dùng check trùng luật với checker để chứng minh kết luận đúng. Lỗi hiếm có thể không hiện trong một lần chạy (lab: 1/3 lần). Judge khác model với agent: chưa kiểm.
