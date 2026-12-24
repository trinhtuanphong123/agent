"""Lấy N email nhận gần nhất từ file .mbox (Google Takeout) thành file Excel để soát và gắn nhãn.

    python lay_email.py "D:/duong/dan/All mail.mbox"            # 250 email -> du_lieu/email_can_soat.xlsx
    python lay_email.py "D:/duong/dan/All mail.mbox" --so 300

Chạy hoàn toàn trên máy, không gọi mạng, không in nội dung email ra màn hình.
Cột text là thứ gate sẽ học: tiêu đề cộng đoạn đầu nội dung, đã che link, địa chỉ email và dãy từ 4 chữ số.
"""
import argparse
import html
import mailbox
import re
import sys
from datetime import timezone
from email.header import decode_header, make_header
from email.utils import parseaddr, parsedate_to_datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

RA = Path(__file__).resolve().parent / "du_lieu" / "email_can_soat.xlsx"
# Takeout ghi nhãn Gmail theo ngôn ngữ của tài khoản
BO_NHAN = {"sent", "drafts", "draft", "spam", "trash", "chat", "đã gửi", "thư đã gửi", "thư nháp", "bản nháp", "thư rác", "thùng rác"}


def giai_ma(v):
    try:
        return str(make_header(decode_header(str(v or ""))))
    except Exception:
        return str(v or "")


def ngay_nhan(m):
    try:
        d = parsedate_to_datetime(str(m["Date"]))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def noi_dung(m):
    plain = trang = ""
    for p in m.walk():
        if p.is_multipart() or p.get_filename() or p.get_content_type() not in ("text/plain", "text/html"):
            continue
        raw = p.get_payload(decode=True) or b""
        try:
            t = raw.decode(p.get_content_charset() or "utf-8", "replace")
        except LookupError:
            t = raw.decode("utf-8", "replace")
        if p.get_content_type() == "text/plain":
            plain = plain or t
        else:
            trang = trang or t
    if plain.strip():
        return plain
    trang = re.sub(r"(?is)<(style|script|head)\b.*?</\1>", " ", trang)
    return html.unescape(re.sub(r"(?s)<[^>]+>", " ", trang))


def lam_sach(t, dai=None, so_toi_thieu=4):
    t = re.sub(r"https?://\S+|www\.\S+", "<link>", t)
    t = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "<email>", t)
    t = re.sub(r"\d(?:[ .-]?\d){%d,}" % (so_toi_thieu - 1), "<số>", t)
    t = re.sub(r"[\x00-\x1f\x7f-\x9f\u00ad\u034f\u200b-\u200f\u2060\ufeff\s]+", " ", t).strip()
    return t[:dai]


HUONG_DAN = (
    "file: chỉ để tham khảo (bản tin, hoá đơn đã trả, thông báo). Cất đi là xong.",
    "act: tạo ra một việc cụ thể (hoá đơn phải trả, giấy cần ký, lịch cần xác nhận).",
    "judge: cần phán đoán thật (yêu cầu mơ hồ, lời đề nghị, thứ có hệ quả).",
    "Lưỡng lự giữa hai nhãn thì chọn judge. Không thêm nhãn mới giữa chừng.",
    "Gắn theo nó là gì, không theo mong muốn. Mỗi email khoảng 5 giây.",
    "bo_di = x: email riêng tư hoặc không muốn dùng. Đừng bỏ chỉ vì khó gắn nhãn, vì gate sẽ gặp đúng loại đó.",
    "Được sửa hoặc xoá chữ trong cột text nếu còn thông tin nhạy cảm.",
)


def ghi_excel(hang, ra, huong_dan, rong_hd=(110,)):
    """hang: danh sách (ngày, người gửi, text). huong_dan: các dòng của sheet hướng dẫn, mỗi dòng một tuple."""
    wb = Workbook()
    ws = wb.active
    ws.title = "email"
    ws.append(["stt", "ngay", "nguoi_gui", "text", "label", "bo_di"])
    giua = Alignment(vertical="top")
    for i, (d, gui, text) in enumerate(hang, 1):
        ws.append([i, d.strftime("%Y-%m-%d")])
        for cot, v in ((3, gui), (4, text)):
            c = ws.cell(i + 1, cot, v)
            c.data_type = "s"          # tiêu đề bắt đầu bằng "=" không thành công thức
            c.alignment = Alignment(wrap_text=True, vertical="top")
        for cot in (1, 2, 5, 6):
            ws.cell(i + 1, cot).alignment = giua
    for c in ws[1]:
        c.font = Font(bold=True)
    for cot, rong in zip("ABCDEF", (6, 12, 26, 100, 10, 8)):
        ws.column_dimensions[cot].width = rong
    ws.freeze_panes = "A2"
    cuoi = len(hang) + 1
    for vung, chon in (("E", '"file,act,judge"'), ("F", '"x"')):
        dv = DataValidation(type="list", formula1=chon, allow_blank=True, showErrorMessage=True)
        ws.add_data_validation(dv)
        dv.add(f"{vung}2:{vung}{cuoi}")

    hd = wb.create_sheet("huong_dan")
    for dong in huong_dan:
        hd.append(dong)
    for hang_hd in hd.iter_rows():
        for c in hang_hd:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for cot, rong in zip("ABC", rong_hd):
        hd.column_dimensions[cot].width = rong
    hd.append([])
    for ten in ("file", "act", "judge"):
        hd.append([f'="Đã gắn {ten}: "&COUNTIF(email!E2:E{cuoi},"{ten}")'])
    hd.append([f'="Còn trống: "&COUNTIFS(email!E2:E{cuoi},"",email!F2:F{cuoi},"")'])
    ra.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ra)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mbox", type=Path)
    ap.add_argument("--so", type=int, default=250)
    ap.add_argument("--dai", type=int, default=500, help="số ký tự nội dung giữ lại")
    ap.add_argument("--ra", type=Path, default=RA)
    a = ap.parse_args()
    if not a.mbox.is_file():
        sys.exit("Không thấy file mbox.")
    if a.ra.exists():
        sys.exit(f"Đã có {a.ra}. Đổi tên file cũ hoặc dùng --ra, để không ghi đè nhãn đã gắn.")

    hop = mailbox.mbox(a.mbox, create=False)
    ds, bo, khong_ngay = [], 0, 0
    for k in hop.iterkeys():
        m = hop[k]
        nhan = {x.strip().lower() for x in giai_ma(m["X-Gmail-Labels"]).split(",")}
        if nhan & BO_NHAN:
            bo += 1
            continue
        d = ngay_nhan(m)
        if d is None:
            khong_ngay += 1
            continue
        ds.append((d, k))
    ds = sorted(ds, key=lambda x: x[0], reverse=True)[:a.so]

    hang = []
    for d, k in ds:
        m = hop[k]
        ten, dia_chi = parseaddr(giai_ma(m["From"]))
        text = lam_sach(lam_sach(giai_ma(m["Subject"])) + ". " + lam_sach(noi_dung(m), a.dai))
        hang.append((d, lam_sach(ten) or dia_chi, text))
    ghi_excel(hang, a.ra, [(x,) for x in HUONG_DAN])
    print(f"Đã ghi {len(ds)} email vào {a.ra}")
    print(f"Bỏ qua {bo} thư gửi đi/nháp/rác, {khong_ngay} thư không đọc được ngày.")


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    main()
