# Bước 3: Đo hai ý

```
python goi_model.py --thu 20     # thử 20 tin lô sửa, ước tính tiền
python goi_model.py              # 3a: hỏi model mọi tin của lô chấm và 249 email B (chạy tiếp được nếu đứt)
python so_sanh.py                # 3a: bảng so classifier, model, Jev; ghép gate với model ($0)
python hoc_lai.py                # 3b: mô phỏng học lại hằng tuần ($0)
```

## 3a. Thứ xịn hơn có thắng baseline không? (ý 6, 7)

- **Cùng tin chấm:** Enron 1.000, SMS 971 (lô chấm của bước 2, cũng là các tin Jev đã chấm). So theo cặp.
- **Model:** model trong `.env`, trả lời một từ, không ví dụ, không học từ nhãn. Prompt viết một lần, chỉ thử trên 20 tin lô sửa để xem có đọc được câu trả lời không; không chỉnh theo độ đúng.
- **Classifier:** pipeline của bài ở 200, 500, 1.000, 3.000 nhãn (điểm đã lưu ở bước 2).
- **Đổi nguồn:** học Enron chấm SMS và ngược lại, ngưỡng và sàn từ quen chọn ở nguồn cũ. Model và Jev không học từ nguồn nào nên không đổi.
- **Ghép gate với model:** tin đi nhanh lấy nhãn của gate, tin đẩy lên lấy nhãn của model. Bước 2 giả định model lớn luôn đúng; đây là chỗ kiểm giả định đó.
- **B, ba nhãn:** model được đọc quy ước gắn nhãn, classifier được chấm bằng cross-validation trên cùng email. Đây là chỗ baseline yếu nhất.

### Dự đoán

1. Cùng nguồn: 200 nhãn thua model vài điểm ở Enron; từ 1.000 nhãn thì ngang hoặc hơn. SMS: model và classifier 1.000 nhãn ngang nhau.
2. Đổi nguồn: classifier rơi xuống gần đoán mò (AUC dưới 0,75), confidence giảm nhưng không đủ để đẩy hết lên; sàn từ quen chặn được phần lớn.
3. Ghép: gate 200 nhãn cộng model đúng ngang model đứng một mình, chỉ gọi khoảng 20% số tin.
4. B: model hơn classifier rõ (macro-F1 hơn ít nhất 0,1) nhưng vẫn dưới 85% độ đúng.

## 3b. Học lại hằng tuần từ những cái đã đẩy lên có đủ không? (ý 8)

Gate khởi đầu: 200 nhãn ngẫu nhiên, bản cuối của bước 2 (ngưỡng theo giá, sai = 20; sàn từ quen). Mỗi tuần 250 tin mới, 8 tuần. Cuối tuần lấy thêm nhãn, học lại, chọn lại ngưỡng và sàn. Nhãn mới là đáp án có sẵn, tức coi model lớn luôn đúng.

| Cách | Nhãn mới mỗi tuần |
|---|---|
| không học lại | 0 |
| chỉ đẩy lên | 30, ngẫu nhiên trong những tin gate đẩy lên |
| trộn | 24 từ tin đẩy lên, 6 ngẫu nhiên từ đường nhanh |
| ngẫu nhiên | 30, ngẫu nhiên trong cả tuần |
| mọi cái đẩy lên | toàn bộ tin đẩy lên; đúng như bài, số nhãn không bằng nhau |

Ba dòng tin:
- **Ổn định:** Enron, và SMS.
- **Chân thư:** từ tuần 4, một nửa số thư thật của Enron có gắn chân thư quảng cáo của Lab 1 (như khi công ty bật chân thư tự động). Đây là lỗi mà gate mắc một cách tự tin, tức chỗ cách của bài đáng ngờ nhất. Tỉ lệ một nửa là mình đặt, nên số tuyệt đối không phải phát hiện; chỉ so giữa các cách.

Chấm trên lô chấm (cùng kiểu trộn chân thư kể từ tuần 4), 24 lần lặp, các cách dùng cùng dòng tin và cùng 200 nhãn đầu. Tính lại TF-IDF từ bảng đếm có sẵn cho nhanh; script tự đối chiếu với pipeline của bài.

### Dự đoán

5. Ổn định: "chỉ đẩy lên" rẻ ngang hoặc rẻ hơn "ngẫu nhiên", vì tin khó dạy được nhiều hơn.
6. Chân thư: "chỉ đẩy lên" hồi phục chậm hơn "trộn"; sau 4 tuần vẫn vứt nhầm nhiều hơn. Nhưng không phải là không hồi phục, vì phần lớn thư có chân thư vẫn được đẩy lên.
7. Tỉ lệ sai trên đường nhanh mà mỗi cách tự ước từ nhãn của mình: "chỉ đẩy lên" lệch nhiều nhất.

Thêm sau khi chạy thử 4 lần lặp: ở dòng "chân thư" mọi cách đều hồi phục sau một tuần, vì vẫn có đủ thư lạ bị đẩy lên. Thêm dòng thứ tư, **chân thư ở thư ngắn**: từ tuần 4, mọi thư thật dưới 50 từ có chân thư quảng cáo. Ở bước 2, gate vứt nhầm khoảng 80% loại này nên ít cái quay lại làm nhãn. Đoán: "chỉ đẩy lên" chậm hơn "trộn" ít nhất một tuần.

Model: Gemini có lúc trả response không có message. Ghi lại `finish_reason`, tính là "không trả lời", không gọi lại cho tới khi được.

## 3c. Khi nhãn mới do chính model gắn (thêm sau khi có kết quả 3a)

3b coi nhãn của model lớn luôn đúng. 3a cho thấy trên đúng những tin bị đẩy lên, model chỉ đúng khoảng 89–96%. Vì vậy chạy lại dòng ổn định với nhãn mới lấy từ model: `python goi_model.py --bo enron_nguon sms_nguon` (8.516 tin, ước tính $0,65, dưới trần), rồi `python hoc_lai.py --nhan-model`. 200 nhãn đầu vẫn là nhãn người. Tin model không trả lời thì không có nhãn. Vẫn chấm bằng đáp án thật.

Đoán: Enron mất một phần lợi ích (đắt hơn nhãn thật 20–40 ở tuần 8). SMS mất gần hết hoặc tệ hơn không học lại, vì lỗi của model lệch hẳn một phía (coi tin thường là spam).
