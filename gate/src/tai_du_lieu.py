"""Tải dữ liệu cho lab gate vào du_lieu/ (không commit). Chỉ tải dữ liệu công khai.

    python tai_du_lieu.py

C  du_lieu/c/*.jsonl              SMS spam và Enron spam có nhãn sẵn, kèm điểm Jev của 2.000 tin
B  du_lieu/enron_can_gan_nhan.xlsx  250 email trong hộp thư đến của Rick Buy, chờ gắn file/act/judge

Có file rồi thì bỏ qua, nên chạy lại không mất nhãn đã gắn.
"""
import argparse
import hashlib
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

import pandas as pd

from lay_email import ghi_excel, lam_sach

DL = Path(__file__).resolve().parent / "du_lieu"
JEV = "https://raw.githubusercontent.com/pniessen/jev-test/5c8e9d3c9bb0c3878f0aead6158e03119116731d/"
C = {
    "sms_spam.jsonl": "b31b618ecd70f193020d8c6dd780988a40c184ea046198a10333ae83a23b4513",
    "enron_train.jsonl": "70929d848613e4db1ec537a5626c1814fd769fc7b82b6fc5c816b11f05d0032a",
    "enron_test.jsonl": "186d5674d3b7c580f80ffdcf42b828c3820029bc66d13c61dc83306c0c578fdb",
    "jev_generic_sms.jsonl": "091e61c630719ff0183c9176bb29507b124692e00d26102c09e2d7ee29b20bdc",
    "jev_generic_enron.jsonl": "fa349763aa762081bcb1dc6a0a9410987465f3d00676fcefbd610d3355ce70c6",
}
ENRON = ("https://huggingface.co/datasets/corbt/enron-emails/resolve/"
         "cfc06c758093d90993abce1a43668fb7357258a6/data/train-00000-of-00003.parquet")
ENRON_SHA = "97165e587875e3e57715c14f63547fedbf664f748de1124122d4d2952c56a9fc"
SO, DAI = 250, 600

# Ví dụ lấy từ cùng hộp thư nhưng KHÔNG nằm trong 250 email phải gắn (đã loại theo tiêu đề).
VI_DU = [
    ("A Composite Sketch of a Chief Risk Officer", "file", "Gửi kết quả một khảo sát đã xong. Đọc cũng được, không đọc cũng không sao."),
    ("Viewing Electronic Pay Stubs", "file", "Thông báo chung cho cả công ty, không ai chờ trả lời."),
    ("Joint Audit and Finance Committee Minutes - August 13, 2001", "act", "Góp ý biên bản trước 11/9. Có việc rõ và có hạn."),
    ("NEW POLL FOR MC EXTENDED MEETING", "act", "Hỏi ngày 18/1 có rảnh không. Chỉ cần xem lịch rồi trả lời."),
    ("Blackberry Mobile Devices", "judge", "Đề xuất dùng ngân sách mua máy cho nhân viên. Phải cân nhắc nên hay không."),
    ("Need Contact", "judge", "Người quen nhờ giới thiệu việc. Giúp tới đâu là tuỳ mình, không có câu trả lời sẵn."),
]
HUONG_DAN = [
    ("Bạn đóng vai", "Trợ lý của Rick Buy, giám đốc quản trị rủi ro ở Enron, năm 2001-2002. Mỗi dòng là một email gửi tới Rick. Câu hỏi duy nhất: Rick phải làm gì với nó?", ""),
    (),
    ("1. Rick có phải làm gì không?", "Không thì chọn file (báo cáo tự động, thông báo, thư gửi cho biết, thư cảm ơn).", ""),
    ("2. Việc đó đã rõ chưa?", "Rõ, cứ thế làm: chọn act (trả lời có rảnh không, góp ý trước hạn, duyệt theo thủ tục, gửi một file).", ""),
    ("3. Còn phải cân nhắc?", "Chọn judge (đề xuất, xin ngoại lệ, tranh luận, việc có hệ quả, yêu cầu mơ hồ).", ""),
    (),
    ("Lưỡng lự", "Giữa hai nhãn bất kỳ thì chọn judge. Khoảng 5 đến 10 giây một email, đừng nghĩ lâu.", ""),
    ("Lịch họp", "Chỉ báo lịch hoặc báo huỷ: file. Hỏi có dự được không: act.", ""),
    ("Duyệt", "Duyệt chi phí theo thủ tục: act. Duyệt một ngoại lệ hay một giao dịch có rủi ro: judge.", ""),
    ("Việc của người khác", "Rick chỉ được cc, câu hỏi dành cho người khác: file.", ""),
    ("Chữ bị cắt", "Mỗi email chỉ giữ 600 ký tự đầu, gate cũng chỉ thấy bấy nhiêu. Gắn theo phần nhìn thấy, không đoán.", ""),
    ("[thư trước]", "Sau dấu này là thư cũ được chuyển tiếp hoặc trả lời kèm.", ""),
    ("bo_di = x", "Chỉ dùng khi chữ hỏng, không đọc được. Khó gắn nhãn thì vẫn gắn judge.", ""),
    ("Quy ước riêng", "Gặp một loại thư lặp lại mà phải tự đặt quy ước thì ghi vào đây, rồi giữ nguyên tới hết.", ""),
    (),
    ("Ví dụ (không nằm trong 250)", "Vì sao", "Nhãn"),
    *[(t, vi_sao, nhan) for t, nhan, vi_sao in VI_DU],
]


def lay(url, sha, ra):
    with urllib.request.urlopen(url, timeout=120) as r, open(ra, "wb") as f:
        h = hashlib.sha256()
        while khuc := r.read(1 << 20):
            h.update(khuc)
            f.write(khuc)
    if h.hexdigest() != sha:
        ra.unlink()
        sys.exit(f"{ra.name}: nội dung khác bản đã dùng lúc lập kế hoạch, đã xoá file tải về.")


def gon(than):
    """Bỏ dòng From/Sent/To/Cc của thư chuyển tiếp, vì danh sách người nhận ăn hết chỗ của nội dung."""
    than = re.sub(r"-{3,}\s*Original Message\s*-{3,}", " [thư trước] ", than)
    than = re.sub(r"(?im)^[ \t>]*(from|sent|to|cc|bcc|importance):.*$", " ", than)
    return re.sub(r"[-_=*~]{4,}", " ", than)


def hop_thu(parquet):
    d = pd.read_parquet(parquet, filters=[("from", "!=", "")])
    d = d[d.file_name.str.startswith("buy-r/inbox/")].sort_values(["date", "message_id"])
    # dữ liệu công khai nên chỉ che dãy từ 7 chữ số (điện thoại), giữ lại năm và số tiền
    d["text"] = [lam_sach(gon(s or ""), so_toi_thieu=7) + ". " + lam_sach(gon(b or ""), DAI, 7) for s, b in zip(d.subject, d.body)]
    d = d[~d["from"].str.contains("rick.buy") & (d.body.str.strip().str.len() >= 20)]
    return d.drop_duplicates("text").reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", type=Path, help="file Enron đã tải sẵn, để khỏi tải lại 185 MB")
    a = ap.parse_args()
    (DL / "c").mkdir(parents=True, exist_ok=True)
    for ten, sha in C.items():
        ra = DL / "c" / ten
        if not ra.exists():
            lay(JEV + ten, sha, ra)
        print(f"C: {ten}, {len(ra.read_text(encoding='utf-8').strip().splitlines())} dòng")

    ra = DL / "enron_can_gan_nhan.xlsx"
    if ra.exists():
        print(f"B: đã có {ra}, giữ nguyên.")
        return
    with tempfile.TemporaryDirectory() as tam:
        pq = a.parquet
        if pq is None:
            pq = Path(tam) / "enron.parquet"
            lay(ENRON, ENRON_SHA, pq)
        d = hop_thu(pq)
    khoa = lambda s: re.sub(r"\s+", " ", s or "").strip().lower()
    vi_du = {khoa(v[0]) for v in VI_DU}
    trung = d.subject.map(khoa).isin(vi_du)
    if d.subject[trung].map(khoa).nunique() != len(vi_du):
        sys.exit("Có ví dụ không khớp tiêu đề nào trong hộp thư.")
    d = d[~trung]
    # lấy cách đều theo thời gian: đủ mọi giai đoạn mà vẫn giữ thứ tự cho phần học lại hằng tuần
    chon = d.iloc[[round(i * (len(d) - 1) / (SO - 1)) for i in range(SO)]]
    ghi_excel([(x.date, x["from"], x.text) for _, x in chon.iterrows()], ra, HUONG_DAN, (44, 100, 10))
    print(f"B: {len(chon)} trong {len(d)} email, ghi vào {ra}")


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    main()
