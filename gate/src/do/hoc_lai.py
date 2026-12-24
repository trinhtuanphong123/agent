"""3b: mô phỏng học lại hằng tuần với các cách lấy nhãn khác nhau. $0, không gọi model."""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.base import clone
from sklearn.feature_extraction.text import CountVectorizer, TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "xay")]
import diem  # noqa: E402
from pha import CHAN_QC  # noqa: E402
from xay import ap, hai_nguong  # noqa: E402

TUAN, MOI, THEM, DOI = 8, 250, 30, 4
CACH = ("không học lại", "chỉ đẩy lên", "trộn", "ngẫu nhiên", "mọi cái đẩy lên")
RA = HERE.parent / "du_lieu" / "do"


class Kho:
    """Bảng đếm 1-2 gram của mọi tin, để mỗi lần học chỉ phải chọn cột có df >= 2."""

    def __init__(self, texts):
        v = CountVectorizer(ngram_range=(1, 2))
        self.A = v.fit_transform(texts).astype(float).tocsr()
        self.B = self.A.copy()
        self.B.data[:] = 1
        self.don = np.array([" " not in w for w in v.get_feature_names_out()])
        self.tong = np.asarray(self.A[:, self.don].sum(1)).ravel()

    def hoc(self, i, y):
        cot = np.flatnonzero(np.asarray(self.B[i].sum(0)).ravel() >= 2)
        t = TfidfTransformer(sublinear_tf=True)
        m = LogisticRegression(max_iter=1000, class_weight="balanced").fit(t.fit_transform(self.A[i][:, cot]), y)
        return cot, t, m

    def cham(self, g, i):
        cot, t, m = g
        X = self.A[i][:, cot]
        phu = np.asarray(X[:, self.don[cot]].sum(1)).ravel() / np.maximum(self.tong[i], 1)
        return m.predict_proba(t.transform(X))[:, 1], phu


def xay_gate(K, i, y):
    """Bản cuối bước 2: ngưỡng theo giá và sàn từ quen, đều lấy từ điểm cross-validation."""
    p, phu = np.empty(len(i)), np.empty(len(i))
    for a, c in StratifiedKFold(5, shuffle=True, random_state=0).split(i, y):
        p[c], phu[c] = K.cham(K.hoc(i[a], y[a]), i[c])
    ng, san = hai_nguong(p, y, 20, 20), np.quantile(phu, 0.05)
    r = np.where(phu >= san, ap(p, *ng), -1)
    tu = (r[r >= 0] != y[r >= 0]).mean() if (r >= 0).any() else np.nan
    return K.hoc(i, y), ng, san, tu


def quyet(K, G, i):
    g, ng, san, _ = G
    p, phu = K.cham(g, i)
    return np.where(phu >= san, ap(p, *ng), -1)


DL = {}


def nap(bo):
    if bo not in DL:
        kho, sua, cham = diem.chia(bo)
        nguon = pd.concat([kho, sua])
        y = np.r_[nguon.label, cham.label]
        goc = [*nguon.text, *cham.text]
        n = len(goc)
        them = [t + CHAN_QC for t in goc] if bo == "enron" else []
        DL[bo] = Kho(goc + them), y, len(nguon), n, np.array([len(t.split()) < 50 for t in goc])
    return DL[bo]


def mot_lan(viec):
    bo, chan, s = viec
    K, y, n_nguon, n, _ = nap(bo)
    rng = np.random.default_rng(s)
    thu = rng.permutation(n_nguon)
    dau, dong = thu[:200], thu[200:200 + TUAN * MOI].reshape(TUAN, MOI)
    # tin thứ i có chân thư nằm ở hàng i + n
    ngan = DL[bo][4]
    dinh = lambda i: np.where((ngan[i] if chan == "ngắn" else rng.random(len(i)) < 0.5) & (y[i] == 0), i + n, i)
    dong = [dinh(d) if chan and w + 1 >= DOI else d for w, d in enumerate(dong)]
    cham = np.arange(n_nguon, n)
    cham_moi = dinh(cham) if chan else cham
    Y = lambda i: y[i % n]
    kq = []
    for cach in CACH:
        nh = dau.copy()
        G = xay_gate(K, nh, Y(nh))
        r_rng = np.random.default_rng(1000 + s)
        for w in range(TUAN):
            tap = cham_moi if chan and w + 1 >= DOI else cham
            r = quyet(K, G, tap)
            nhanh = r >= 0
            sai = nhanh & (r != Y(tap))
            co = tap >= n
            kq.append(dict(bo=bo, chan=chan, s=s, cach=cach, tuan=w + 1, nhan=len(nh), nhanh=nhanh.mean(), ti_le_sai=sai.sum() / max(nhanh.sum(), 1),
                           gia=((~nhanh).sum() + 20 * sai.sum()) / len(tap) * 1000, tu_uoc=G[3], sai_chan=(sai & co).sum() / co.sum() if co.any() else np.nan))
            if cach == "không học lại":
                continue
            d = dong[w]
            r = quyet(K, G, d)
            len_, nhanh_ = d[r < 0], d[r >= 0]
            lay = lambda t, k: r_rng.choice(t, min(k, len(t)), replace=False)
            if cach == "chỉ đẩy lên":
                moi = lay(len_, THEM)
            elif cach == "trộn":
                moi = np.r_[lay(len_, THEM - 6), lay(nhanh_, 6)]
            elif cach == "ngẫu nhiên":
                moi = lay(d, THEM)
            else:
                moi = len_
            nh = np.r_[nh, moi].astype(int)
            G = xay_gate(K, nh, Y(nh))
    return kq


CACH_M = (("không học lại", None, "thật"), ("chỉ đẩy lên", 30, "thật"), ("chỉ đẩy lên", 30, "model"), ("mọi cái đẩy lên", 0, "thật"), ("mọi cái đẩy lên", 0, "model"), ("ngẫu nhiên", 30, "model"))


def nhan_model_lan(viec):
    """3c: dòng ổn định, nhãn mới lấy từ câu trả lời của model thay vì đáp án."""
    from so_sanh import nhan_model
    bo, s = viec
    K, y, n_nguon, n, _ = nap(bo)
    ym = np.r_[nhan_model(bo + "_nguon"), y[n_nguon:]]
    thu = np.random.default_rng(s).permutation(n_nguon)
    dau, dong = thu[:200], thu[200:200 + TUAN * MOI].reshape(TUAN, MOI)
    cham = np.arange(n_nguon, n)
    m_cham = nhan_model(bo)
    kq = []
    for cach, k, nguon in CACH_M:
        nh, yn = dau.copy(), y[dau].copy()
        G, rr = xay_gate(K, nh, yn), np.random.default_rng(1000 + s)
        for w in range(TUAN):
            r = quyet(K, G, cham)
            nhanh = r >= 0
            sai = nhanh & (r != y[cham])
            kq.append(dict(bo=bo, s=s, cach=f"{cach}, nhãn {nguon}", tuan=w + 1, nhanh=nhanh.mean(), ti_le_sai=sai.sum() / max(nhanh.sum(), 1), vut=(sai & (r == 1)).sum(), lot=(sai & (r == 0)).sum(),
                           gia=((~nhanh).sum() + 20 * sai.sum()) / len(cham) * 1000, tu_uoc=G[3], he=np.mean(np.where(nhanh, r, m_cham) == y[cham]),
                           nhan_sai=np.mean(yn[200:] != y[nh[200:]]) if len(nh) > 200 else np.nan))
            if k is None:
                continue
            d = dong[w]
            ung = d if cach == "ngẫu nhiên" else d[quyet(K, G, d) < 0]
            moi = rr.choice(ung, min(k, len(ung)), replace=False) if k else ung
            lab = (y if nguon == "thật" else ym)[moi]
            nh, yn = np.r_[nh, moi[lab >= 0]].astype(int), np.r_[yn, lab[lab >= 0]].astype(int)
            G = xay_gate(K, nh, yn)
    return kq


def chay_3c(lan=24):
    with ProcessPoolExecutor(12) as ex:
        d = pd.DataFrame(x for k in ex.map(nhan_model_lan, [(b, s) for b in ("enron", "sms") for s in range(lan)]) for x in k)
    d.to_csv(RA / "nhan_model.csv", index=False)
    ten = [f"{c}, nhãn {g}" for c, _, g in CACH_M]
    for b, g in d.groupby("bo"):
        print(f"\n=== 3c {b}, ổn định, {lan} lần; trung bình")
        print(g.pivot_table(index="cach", columns="tuan", values="gia").reindex(ten).round(0).to_string())
        print(g[g.tuan == TUAN].groupby("cach")[["nhanh", "ti_le_sai", "vut", "lot", "tu_uoc", "he", "nhan_sai"]].mean().reindex(ten).round(4).to_string())
        c = g[g.tuan == TUAN].pivot(index="s", columns="cach", values="gia")
        for a, b2 in ((ten[2], ten[1]), (ten[4], ten[3]), (ten[2], ten[0]), (ten[4], ten[0]), (ten[5], ten[2])):
            h = c[a] - c[b2]
            print(f"  '{a}' trừ '{b2}': {h.mean():+.0f} (±{1.96 * h.std() / len(h) ** .5:.0f}), đắt hơn {(h > 0).sum()}/{len(h)}")


def doi_chieu():
    K, y, n_nguon, n, _ = nap("sms")
    kho, sua, cham = diem.chia("sms")
    t = [*kho.text, *sua.text, *cham.text]
    i, c = np.arange(200), np.arange(n_nguon, n)
    a = clone(diem.MAU).fit([t[j] for j in i], y[i]).predict_proba([t[j] for j in c])[:, 1]
    b = K.cham(K.hoc(i, y[i]), c)[0]
    assert np.abs(a - b).max() < 1e-3, np.abs(a - b).max()
    print(f"đối chiếu với pipeline của bài: lệch lớn nhất {np.abs(a - b).max():.1e}")


def main():
    doi_chieu()
    RA.mkdir(parents=True, exist_ok=True)
    if "--nhan-model" in sys.argv:
        return chay_3c()
    lan = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    viec = [(b, c, s) for b, c in (("enron", "nửa"), ("enron", "ngắn"), ("enron", ""), ("sms", "")) for s in range(lan)]
    with ProcessPoolExecutor(10) as ex:
        d = pd.DataFrame(x for k in ex.map(mot_lan, viec) for x in k)
    d.to_csv(RA / "hoc_lai.csv", index=False)
    for (b, c), g in d.groupby(["bo", "chan"]):
        print(f"\n=== {b}, {'chân thư (' + c + ') từ tuần ' + str(DOI) if c else 'ổn định'}, {lan} lần; trung bình")
        for cot, k in (("gia", 0), ("nhanh", 3), ("ti_le_sai", 4), ("tu_uoc", 4), ("sai_chan", 3), ("nhan", 0)):
            if g[cot].notna().any():
                print(cot)
                print(g.pivot_table(index="cach", columns="tuan", values=cot).reindex(CACH).round(k).to_string())
        cuoi = g[g.tuan == TUAN].pivot(index="s", columns="cach", values="gia")
        for x in CACH:
            if x != "chỉ đẩy lên":
                h = cuoi[x] - cuoi["chỉ đẩy lên"]
                print(f"  tuần {TUAN}, giá '{x}' trừ 'chỉ đẩy lên', theo cặp: {h.mean():+.0f} (±{1.96 * h.std() / len(h) ** .5:.0f}); đắt hơn ở {(h > 0).sum()}/{len(h)} lần")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
