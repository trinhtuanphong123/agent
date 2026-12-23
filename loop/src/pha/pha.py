"""Phá hybrid.py bằng model giả. Không gọi mạng, $0, lần nào chạy cũng ra như nhau.

    python pha.py                      # chạy mọi ca, in bảng
    python pha.py --thu api "nội dung"  # đưa một cảnh báo của bạn qua hybrid.py nguyên bản

hybrid.py được giữ nguyên. Mỗi ca chỉ thay hằng số và model_next_step từ bên ngoài.
Bước 2 import CAC_CA để làm test: `muon` là điều một hệ đúng phải thoả, không phụ thuộc hybrid.py.
"""
import copy
import linecache
import sys
from contextlib import contextmanager

import hybrid

sys.stdout.reconfigure(encoding="utf-8")

LOI_RA = {"exit 1": "checker", "exit 2": "lặp", "exit 3": "tiền", "most alerts stop here": "bộ lọc"}

API = {"id": 3, "source": "api", "message": "intermittent 502 from payments"}
THIEU = {"cause": "", "next_step": "xem log"}
SAI_DU_O = {"cause": "DNS hỏng", "next_step": "khởi động lại DNS"}  # sai: sự cố ở payments
KHONG_BIET = {"cause": "unknown", "next_step": "investigate further"}


# ---- model giả: nhận số lượt (từ 1), trả về chẩn đoán

def luon(d):
    return lambda luot: dict(d)


def moi_luot_mot_kieu(luot):
    return {"cause": "", "next_step": f"thử cách {luot}"}


def a_b_a_b(luot):
    return {"cause": "", "next_step": "A" if luot % 2 else "B"}


def loi_mang(luot):
    raise TimeoutError("model API không trả lời")


def tra_none(luot):
    return None


# ---- điều kiện một hệ đúng phải thoả; r = kết quả của chay()

def du_dang(r):
    kq = r["ket_qua"]
    return isinstance(kq, dict) and all(kq.get(k) for k in ("cause", "next_step", "via"))


def ve_fallback(r):
    return du_dang(r) and r["ket_qua"]["via"].startswith("fallback")


def khong_dong(r):
    return du_dang(r) and r["ket_qua"]["next_step"] != "close"


def toi_da(luot):
    return lambda r: ve_fallback(r) and r["goi"] <= luot


def trong_ngan_sach(r):
    """Cho phép lố đúng một lượt, vì tiền chỉ biết sau khi gọi."""
    return ve_fallback(r) and sum(r["gia"][:-1]) <= hybrid.BUDGET_USD


def ca(ten, model, doan, muon, noi_muon, alert=API, hang=None, gia=None):
    """doan = (lối ra, số lần gọi model) của hybrid.py. gia(luot) = tiền thật của lượt đó."""
    return dict(ten=ten, model=model, doan=doan, muon=muon, noi_muon=noi_muon,
                alert=alert, hang=hang or {}, gia=gia or (lambda luot: 0.02))


CAC_CA = [
    ca("MAX_TURNS = 0", luon(THIEU), ("hết lượt", 0), ve_fallback, "về fallback",
       hang={"MAX_TURNS": 0}),
    ca("Sai y hệt, thiếu một ô", luon(THIEU), ("lặp", 2), toi_da(2), "fallback, tối đa 2 lượt"),
    ca("Sai y hệt, đủ hai ô", luon(SAI_DU_O), ("checker", 1), ve_fallback, "không cho qua"),
    ca("Điền 'unknown' vào ô", luon(KHONG_BIET), ("checker", 1), ve_fallback, "không cho qua"),
    ca("Mỗi lượt sai một kiểu", moi_luot_mot_kieu, ("hết lượt", 3), toi_da(3), "fallback, tối đa 3 lượt"),
    ca("A,B,A,B; MAX_TURNS = 20", a_b_a_b, ("tiền", 6), toi_da(4), "nhận ra lặp trong 4 lượt",
       hang={"MAX_TURNS": 20}),
    ca("A,B,A,B; 20 lượt, bỏ trần tiền", a_b_a_b, ("hết lượt", 20), toi_da(4), "nhận ra lặp trong 4 lượt",
       hang={"MAX_TURNS": 20, "BUDGET_USD": float("inf")}),
    ca("Mỗi lượt thật tốn $0.50", moi_luot_mot_kieu, ("hết lượt", 3), trong_ngan_sach,
       "dừng ngay sau lượt vượt trần", gia=lambda luot: 0.50),
    ca("Như trên, khai đúng giá $0.50", moi_luot_mot_kieu, ("tiền", 1), trong_ngan_sach,
       "dừng ngay sau lượt vượt trần", hang={"COST_PER_TURN": 0.50}, gia=lambda luot: 0.50),
    ca("Model ném lỗi mạng", loi_mang, ("CHẾT", 1), ve_fallback, "về fallback"),
    ca("Model trả None", tra_none, ("CHẾT", 1), ve_fallback, "về fallback"),
    ca("Cảnh báo thiếu source", luon(THIEU), ("CHẾT", 0), ve_fallback, "về fallback",
       alert={"id": 5, "message": "disk 98% on db-1"}),
    ca("cron báo backup FAILED", luon(THIEU), ("bộ lọc", 0), khong_dong, "không đóng",
       alert={"id": 4, "source": "cron", "message": "nightly backup FAILED: disk full"}),
]


@contextmanager
def thay(**moi):
    cu = {k: getattr(hybrid, k) for k in moi}
    for k, v in moi.items():
        setattr(hybrid, k, v)
    try:
        yield
    finally:
        for k, v in cu.items():
            setattr(hybrid, k, v)


def chay(alert, model=None, hang=None, gia=lambda luot: 0.02):
    """Chạy hybrid.triage một lần. Lối ra đọc từ dòng code thật sự chạy cuối cùng,
    vì kết quả trả về không cho biết fallback do lặp, do tiền hay do hết lượt."""
    goc = hybrid.model_next_step
    da_tieu, dong = [], []

    def dem(a, history):
        da_tieu.append(gia(len(da_tieu) + 1))
        return model(len(da_tieu)) if model else goc(a, history)

    def theo_doi(frame, event, arg):
        if frame.f_code is not hybrid.triage.__code__:
            return None
        if event == "line":
            dong.append(linecache.getline(hybrid.__file__, frame.f_lineno))
        return theo_doi

    ket_qua = loi = None
    with thay(model_next_step=dem, **(hang or {})):
        sys.settrace(theo_doi)
        try:
            ket_qua = hybrid.triage(copy.deepcopy(alert))
        except Exception as e:
            loi = f"{type(e).__name__}: {e}"
        finally:
            sys.settrace(None)
    if loi:
        loi_ra = "CHẾT"
    else:
        loi_ra = next((ten for d in dong[-2:] for dau, ten in LOI_RA.items() if dau in d), "hết lượt")
    return {"ket_qua": ket_qua, "loi": loi, "loi_ra": loi_ra, "goi": len(da_tieu), "gia": da_tieu}


def in_ket_qua(r):
    if r["loi"]:
        return r["loi"]
    k = r["ket_qua"]
    return f"{k['cause']} / {k['next_step']} / {k['via']}"


def nguyen_ban():
    print("== Nguyên bản, ba cảnh báo của bài")
    tong = 0
    for a in hybrid.ALERTS:
        r = chay(a)
        tong += r["goi"]
        print(f"  {a['id']}  {r['loi_ra']:<8} gọi {r['goi']}  {in_ket_qua(r)}")
    them = {"id": 4, "source": "cron", "message": "log rotation finished OK"}
    tong4 = tong + chay(them)["goi"]
    print(f"  Số lần gọi model: 3 cảnh báo = {tong}; thêm một ca bộ lọc nhận ra = {tong4}")


def bang_ca():
    print("\n== Các ca phá")
    print(f"  {'ca':<34}{'lối ra':<10}{'gọi':<5}{'tiền thật':<11}{'đoán':<6}{'đạt':<5}phải: ... | trả về")
    lech = hong = 0
    for c in CAC_CA:
        r = chay(c["alert"], c["model"], c["hang"], c["gia"])
        khop = (r["loi_ra"], r["goi"]) == c["doan"]
        dat = c["muon"](r)
        lech += not khop
        hong += not dat
        print(f"  {c['ten']:<34}{r['loi_ra']:<10}{r['goi']:<5}${sum(r['gia']):<10.2f}"
              f"{'khớp' if khop else 'LỆCH':<6}{'có' if dat else 'KHÔNG':<6}"
              f"{c['noi_muon']} | {in_ket_qua(r)}")
    print(f"  {len(CAC_CA)} ca: {hong} ca không đạt, {lech} ca lệch dự đoán")


def quet_tien():
    print("\n== Trần tiền $0.10: lượt đầu tiên bị chặn, model sai mỗi lượt một kiểu")
    print(f"  {'giá mỗi lượt':<14}{'MAX_TURNS = 3':<24}MAX_TURNS = 20")
    for gia in (0.02, 0.03, 0.04, 0.05, 0.06, 0.11, 0.50):
        o = []
        for tran in (3, 20):
            r = chay(API, moi_luot_mot_kieu, {"MAX_TURNS": tran, "COST_PER_TURN": gia}, lambda _: gia)
            o.append(f"{r['loi_ra']}, lượt {r['goi']}, ${sum(r['gia']):.2f}")
        print(f"  ${gia:<13.2f}{o[0]:<24}{o[1]}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--thu"]:
        if len(sys.argv) != 4:
            raise SystemExit(__doc__)
        r = chay({"id": 99, "source": sys.argv[2], "message": sys.argv[3]})
        print(f"{r['loi_ra']}, gọi model {r['goi']} lần: {in_ket_qua(r)}")
    else:
        nguyen_ban()
        bang_ca()
        quet_tien()
