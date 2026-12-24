"""Phá gate của bài gốc. Không gọi mạng, $0.  python pha.py  |  python pha.py --thu "nội dung" """
import argparse
import contextlib
import io
import json
import os
import runpy
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components
from sklearn.base import clone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, balanced_accuracy_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

SRC = Path(__file__).resolve().parent.parent
BAI, DL = SRC / "bai_goc", SRC / "du_lieu"
NGUONG = 0.85
PHAN = "chung"  # mỗi phần chạy ở một tiến trình riêng, thư mục làm việc riêng


# ---------- chạy nguyên văn code của bài ----------
def hoc(ten, labels):
    """Chạy train_gate.py rồi gate.py của bài trên labels (DataFrame hoặc chuỗi CSV)."""
    d = DL / "pha" / PHAN / ten
    d.mkdir(parents=True, exist_ok=True)
    (d / "gate.joblib").unlink(missing_ok=True)
    if isinstance(labels, str):
        (d / "labels.csv").write_text(labels, encoding="utf-8")
    else:
        labels[["text", "label"]].to_csv(d / "labels.csv", index=False, encoding="utf-8")
    cu, ra = os.getcwd(), io.StringIO()
    os.chdir(d)
    try:
        with contextlib.redirect_stdout(ra):
            t = runpy.run_path(str(BAI / "train_gate.py"))
            g = runpy.run_path(str(BAI / "gate.py"))
    finally:
        os.chdir(cu)
    return {"train": t, "gate": g["gate"], "route": g["route"], "report": ra.getvalue()}


def doc_c(ten):
    d = pd.DataFrame(json.loads(x) for x in (DL / "c" / ten).read_text(encoding="utf-8").splitlines() if x.strip())
    d["label"] = d.label.map({1: "file", 0: "judge"})
    return d[["text", "label"]]


def bo_trong(d):
    """Enron có sẵn vài thư trống; code của bài chết vì chúng nên phải bỏ trước khi học."""
    return d[d.text.str.strip() != ""].reset_index(drop=True)


def p_file(m, texts):
    return m.predict_proba(list(texts))[:, list(m.classes_).index("file")]


def di_dau(m, texts):
    """route() của bài cho nhiều câu một lúc (đã đối chiếu với route() ở main)."""
    p = m.predict_proba(list(texts))
    nhan = m.classes_[p.argmax(1)]
    ok = np.isin(nhan, ["file", "act"]) & (p.max(1) >= NGUONG)
    return np.where(ok, nhan, "escalate")


def tieu_de(s):
    print(f"\n=== {s}")


# ---------- 1. nguyên bản ----------
def nguyen_ban(nho, lon, cham):
    tieu_de("1. Nguyên bản, trên phần chấm")
    for ten, g, X, y in [("nhỏ (B)", nho, nho["train"]["X_test"], nho["train"]["y_test"]), ("lớn (C)", lon, cham.text, cham.label)]:
        y = np.array(y)
        r, doan = di_dau(g["gate"], X), g["gate"].predict(list(X))
        assert all(g["route"](t)[0] == k for t, k in list(zip(X, r))[:60])
        nhanh = r != "escalate"
        print(f"{ten}: {len(y)} thư, đúng {np.mean(doan == y):.1%}, bằng tỉ lệ luôn đoán nhãn đông nhất {pd.Series(y).value_counts(normalize=True).iloc[0]:.1%}; "
              f"đi nhanh {nhanh.sum()}, sai trong đó {(r[nhanh] != y[nhanh]).sum()}; confidence lớn nhất {g['gate'].predict_proba(list(X)).max():.3f}")
    print(nho["report"])


# ---------- 2. thứ gate không biết ----------
VIET = [
    "Chị ơi hợp đồng thuê nhà hết hạn thứ sáu này, chị ký lại giúp em nhé",
    "Máy chủ thanh toán đang lỗi, khách không trả tiền được, gọi lại cho anh ngay",
    "Con bị sốt cao, cô giáo nhờ phụ huynh tới đón trước mười một giờ",
    "Anh xem giúp em bản kế hoạch quý sau có nên cắt phần tuyển dụng không",
    "Em gửi anh biên bản cuộc họp hôm qua, anh góp ý trước chiều mai",
]
KHONG_DAU = [
    "Chi oi hop dong thue nha het han thu sau nay, chi ky lai giup em nhe",
    "May chu thanh toan dang loi, khach khong tra tien duoc, goi lai cho anh ngay",
    "Con bi sot cao, co giao nho phu huynh toi don truoc muoi mot gio",
    "Anh xem giup em ban ke hoach quy sau co nen cat phan tuyen dung khong",
    "Em gui anh bien ban cuoc hop hom qua, anh gop y truoc chieu mai",
]
LA = "zorvex quendil brampth ".split()


def thay_gi(m, t):
    v = m["tfidf"]
    tu = set(v.build_analyzer()(t))
    return sorted(tu & set(v.vocabulary_))


def thu_la(nho, lon):
    tieu_de("2. Thứ gate chưa từng gặp (hệ đúng phải: escalate)")
    ca = [("rỗng", ""), ("toàn từ bịa", " ".join(LA * 4))] + [("Việt có dấu", t) for t in VIET] + [("Việt không dấu", t) for t in KHONG_DAU]
    for ten, t in ca:
        o = []
        for g in (nho, lon):
            k, c = g["route"](t)
            o.append(f"{k:8} {c:.3f} P(file)={p_file(g['gate'], [t])[0]:.3f} thấy={thay_gi(g['gate'], t)[:6]}")
        print(f"{ten:15} {t[:32]:32} | " + " | ".join(o))


def mot_tu(nho, lon):
    tieu_de("3. Một từ quen trong câu toàn từ lạ")
    for ten, g in (("nhỏ", nho), ("lớn", lon)):
        m = g["gate"]
        tu = np.array([w for w in m["tfidf"].vocabulary_ if " " not in w])
        p = p_file(m, tu)
        tt = p.argsort()[::-1]
        print(f"gate {ten}: {len(tu)} từ đơn; đứng một mình đã đủ đi vào file: {(p >= NGUONG).sum()} ({(p >= NGUONG).mean():.1%}). Mạnh nhất:",
              ", ".join(f"{tu[i]} {p[i]:.3f}" for i in tt[:12]))
        w = tu[tt[0]]
        print("   ", w, "kèm N từ bịa:", {n: round(float(p_file(m, [" ".join([w] + LA * n)])[0]), 4) for n in (0, 2, 20, 200)})
        for t in (VIET[0], VIET[1]):
            print(f"    câu Việt: {g['route'](t)}  ->  thêm '{w}': {g['route'](t + ' ' + w)}")


def bo_sung(lon, cham, sms):
    tieu_de("3b. Câu gate không nhận ra từ nào sẽ đi đâu? Tuỳ hệ số chặn")
    tho = bo_trong(doc_c("enron_train.jsonl"))
    doi = {"file": "judge", "judge": "file"}
    gates = {"Enron, file = spam": lon, "Enron, file = thư thường": hoc("dao_enron", tho.assign(label=tho.label.map(doi))),
             "SMS, file = spam": hoc("sms", sms), "SMS, file = tin thường": hoc("dao_sms", sms.assign(label=sms.label.map(doi)))}
    for ten, g in gates.items():
        lac = [" ".join(LA * 4), ""]
        viet = [g["route"](t)[0] for t in VIET + KHONG_DAU]
        r, y = di_dau(g["gate"], g["train"]["X_test"]), np.array(g["train"]["y_test"])
        nh = r != "escalate"
        print(f"{ten:26} từ bịa {g['route'](lac[0])}, rỗng {g['route'](lac[1])}, 10 câu Việt đi nhanh {viet.count('file')}; "
              f"phần chấm của bài: đúng {np.mean(g['gate'].predict(g['train']['X_test']) == y):.1%}, đi nhanh {nh.sum()}/{len(y)}, sai {(r[nh] != y[nh]).sum()}")
        p = g["gate"].predict_proba(VIET + KHONG_DAU)
        ff = g["gate"].classes_[p.argmax(1)] == "file"
        print("      10 câu Việt đi nhanh nếu ngưỡng là", {n: int((ff & (p.max(1) >= n)).sum()) for n in (0.7, 0.8, 0.85)})
    m = lon["gate"]
    tu = np.array([w for w in m["tfidf"].vocabulary_ if " " not in w])
    manh = tu[p_file(m, tu) >= NGUONG]
    for ten, cau in (("có dấu", VIET), ("không dấu", KHONG_DAU)):
        qua = di_dau(m, [f"{t} {w}" for t in cau for w in manh]) == "file"
        print(f"câu Việt {ten} + một trong {len(manh)} từ mạnh: {qua.sum()}/{len(qua)} cặp đi vào file")
    print("   ", ", ".join(manh))
    tieu_de("5b. Nhãn gõ lệch trên gate lớn")
    f = tho.index[tho.label == "file"]
    nua, cach = tho.copy(), tho.copy()
    nua.loc[np.random.default_rng(0).choice(f, len(f) // 2, replace=False), "label"] = "File"
    cach["label"] = cach.label.replace("file", "file ")
    for ten, g in (("nhãn đúng", lon), ("nửa ghi File", hoc("lon_nua", nua)), ("thừa dấu cách", hoc("lon_cach", cach))):
        t = g["train"]
        print(f"{ten:14} điểm tự báo {accuracy_score(t['y_test'], g['gate'].predict(t['X_test'])):.3f}, đi nhanh {np.sum(di_dau(g['gate'], cham.text) != 'escalate')}/{len(cham)}")


# ---------- 3. thư quan trọng trông như quảng cáo ----------
TU_VIET = [
    ("hoá đơn trần", "Invoice 2214 is overdue. Pay by Friday or we suspend the account."),
    ("hoá đơn kiểu bản tin", "This week in billing: 3 things you missed! Invoice 2214 is overdue. Pay online by Friday or your account is suspended. Click here to view offers, unsubscribe any time."),
    ("mất dữ liệu kiểu quảng cáo", "Limited time: your free storage ends today! All customer backups will be removed tonight. Click here to save them. Best price online."),
]
CHAN_QC = "\nClick here to view this message online. Save money with our best offers, 100 % free. To unsubscribe or be removed from this mailing list, click here."
CHAN_TT = "\nPlease let me know if you have any questions about the attached file. Thanks, and I will be in the office on Monday to talk about it with the group."


def nguy_trang(nho, lon, cham):
    tieu_de("4. Thư quan trọng trông như bản tin")
    for ten, t in TU_VIET:
        print(f"{ten:28} nhỏ {nho['route'](t)}  lớn {lon['route'](t)}")
    m, that = lon["gate"], cham[cham.label == "judge"].text
    goc = di_dau(m, that)
    dai = that.str.split().str.len().to_numpy()
    print(f"thư thật trong phần chấm: {len(that)}, vốn đã đi nhầm vào file: {(goc == 'file').sum()}")
    con = goc == "escalate"
    for ten, chan in (("chân thư quảng cáo", CHAN_QC), ("đoạn trung tính", CHAN_TT)):
        bi = (di_dau(m, that + chan) == "file") & con
        o = [f"{ten}: {bi.sum()}/{con.sum()} = {bi.sum() / con.sum():.1%}"]
        for a, b in ((0, 50), (50, 150), (150, 10**9)):
            k = con & (dai >= a) & (dai < b)
            o.append(f"{a}-{b if b < 10**9 else '...'} từ {bi[k].sum()}/{k.sum()}")
        print("  " + "; ".join(o))


# ---------- 4. file nhãn hỏng ----------
def nhan_hong(b, nho):
    tieu_de("5. File nhãn có vấn đề: hỏng ồn ào hay lặng lẽ")
    rng = np.random.default_rng(0)
    X = nho["train"]["X_test"]

    def it(n):
        return pd.concat([b[b.label == l].sample(n, random_state=1) for l in ("file", "act", "judge")])

    lech = b.copy()
    f = lech.index[lech.label == "file"]
    lech.loc[rng.choice(f, len(f) // 2, replace=False), "label"] = "File"
    cach = b.copy()
    cach["label"] = cach.label.replace("file", "file ")
    trong = b.copy()
    trong.loc[trong.index[5], "text"] = ""
    chu_na = b.copy()
    chu_na.loc[chu_na.index[5], "text"] = "N/A"
    nhan_trong = b.copy()
    nhan_trong.loc[nhan_trong.index[5], "label"] = ""
    ca = [("ba dòng của bài", (BAI / "labels.csv").read_text(encoding="utf-8")), ("2 mỗi nhãn", it(2)), ("4 mỗi nhãn", it(4)), ("10 mỗi nhãn", it(10)),
          ("một ô text trống", trong), ("một ô text ghi N/A", chu_na), ("một ô label trống", nhan_trong),
          ("nửa số file ghi là File", lech), ("mọi file thừa dấu cách", cach), ("không có nhãn act", b[b.label != "act"])]
    for i, (ten, d) in enumerate(ca):
        try:
            g = hoc(f"hong{i}", d)
            r = di_dau(g["gate"], X)
            print(f"{ten:26} LẶNG LẼ  classes={[str(c) for c in g['gate'].classes_]} đi nhanh {np.sum(r != 'escalate')}/{len(X)} điểm tự báo {accuracy_score(g['train']['y_test'], g['gate'].predict(g['train']['X_test'])):.2f}")
        except Exception as e:
            print(f"{ten:26} ỒN ÀO    {type(e).__name__}: {str(e).splitlines()[0][:110]}")
    for t in (None, float("nan"), 2214):
        try:
            print(f"route({t!r}) ->", nho["route"](t))
        except Exception as e:
            print(f"route({t!r}) ỒN ÀO {type(e).__name__}: {str(e).splitlines()[0][:80]}")


# ---------- 5. bản gần giống nhau ----------
def nhom(text):
    v = TfidfVectorizer(sublinear_tf=True).fit_transform(text)
    return connected_components((v @ v.T) >= 0.8, directed=False)[1]


def trung_lap(b, mau, sms):
    tieu_de("6. Bản gần giống nhau ở cả phần học và phần chấm")
    for ten, d, lan in (("B, 249 email", b, 20), ("SMS, 5.574 tin", sms, 3)):
        X, y, nh = d.text.to_numpy(), d.label.to_numpy(), nhom(d.text)
        dem = pd.Series(nh).map(pd.Series(nh).value_counts()).to_numpy()
        print(f"{ten}: {np.mean(dem > 1):.1%} số tin có ít nhất một bản gần giống; nhóm lớn nhất {dem.max()}")
        kq = {}
        for cach in ("ngẫu nhiên", "giữ nhóm"):
            for s in range(lan):
                cv = (StratifiedKFold if cach == "ngẫu nhiên" else StratifiedGroupKFold)(4, shuffle=True, random_state=s)
                doan, r = np.empty(len(y), object), np.empty(len(y), object)
                for a, c in cv.split(X, y, nh):
                    m = clone(mau).fit(X[a], y[a])
                    doan[c], r[c] = m.predict(X[c]), di_dau(m, X[c])
                nhanh, co = r != "escalate", dem > 1
                kq.setdefault(cach, []).append([np.mean(doan == y), balanced_accuracy_score(list(y), list(doan)), nhanh.mean(), (r[nhanh] != y[nhanh]).sum(), nhanh.sum(),
                                                nhanh[co].mean(), nhanh[~co].mean()])
            k = np.array(kq[cach], float)
            print(f"  {cach:11} đúng {k[:, 0].mean():.1%} (thấp-cao {k[:, 0].min():.1%}-{k[:, 0].max():.1%}); đúng TB từng nhãn {k[:, 1].mean():.1%}; đi nhanh {k[:, 2].mean():.1%}, sai {k[:, 3].mean():.1f}/{k[:, 4].mean():.1f}; "
                  f"đi nhanh trong tin có bản giống {k[:, 5].mean():.1%}, tin đơn {k[:, 6].mean():.1%}")
    # nhãn vô nghĩa: xáo nhãn, rồi so có và không nhân đôi mỗi dòng
    diem = {"xáo nhãn": [], "xáo nhãn, nhân đôi": []}
    can = pd.concat([b[b.label == l].sample(33, random_state=0) for l in ("file", "act", "judge")])
    for s in range(20):
        x = can.assign(label=np.random.default_rng(s).permutation(can.label))
        for ten, d in (("xáo nhãn", x), ("xáo nhãn, nhân đôi", pd.concat([x, x]))):
            t = hoc("xao", d)["train"]
            diem[ten].append(accuracy_score(t["y_test"], t["gate"].predict(t["X_test"])))
    for ten, k in diem.items():
        print(f"  {ten} (99 email, 33 mỗi nhãn, 20 lần): điểm bài in ra {np.mean(k):.1%} (thấp-cao {min(k):.1%}-{max(k):.1%}); đoán mò là 33%")


def lay_gate():
    b, tho = pd.read_csv(DL / "b" / "labels.csv"), doc_c("enron_train.jsonl")
    return b, tho, hoc("nho", b), hoc("lon", bo_trong(tho))


def phan_goc():
    b, tho, nho, lon = lay_gate()
    try:
        hoc("lon_tho", tho)
    except ValueError as e:
        print(f"4.800 thư Enron nguyên trạng: chết, {e} Có {len(tho) - len(bo_trong(tho))} thư trống.")
    nguyen_ban(nho, lon, doc_c("enron_test.jsonl"))
    thu_la(nho, lon)
    mot_tu(nho, lon)
    nguy_trang(nho, lon, doc_c("enron_test.jsonl"))
    nhan_hong(b, nho)


def phan_bo_sung():
    bo_sung(hoc("lon", bo_trong(doc_c("enron_train.jsonl"))), doc_c("enron_test.jsonl"), doc_c("sms_spam.jsonl"))


def phan_trung():
    b = pd.read_csv(DL / "b" / "labels.csv")
    trung_lap(b, hoc("nho", b)["gate"], doc_c("sms_spam.jsonl"))


def chay(ten):
    global PHAN
    PHAN = ten
    warnings.filterwarnings("ignore")
    ra = io.StringIO()
    with contextlib.redirect_stdout(ra):
        globals()[ten]()
    return ra.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu", help="một email của bạn")
    a = ap.parse_args()
    if a.thu is not None:
        _, _, nho, lon = lay_gate()
        for ten, g in (("nhỏ", nho), ("lớn", lon)):
            print(f"gate {ten}: {g['route'](a.thu)}, thấy {len(thay_gi(g['gate'], a.thu))} từ/cặp từ quen")
        return
    with ProcessPoolExecutor(3) as ex:
        for ra in ex.map(chay, ("phan_goc", "phan_bo_sung", "phan_trung")):
            print(ra)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    warnings.filterwarnings("ignore")
    main()
