"""Hai phép kiểm trên bản cuối: chân thư quảng cáo của Lab 1, và 249 email ba nhãn của B. $0."""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import StratifiedKFold, cross_val_predict

import diem
from xay import ap, hai_nguong, nguong, tai

from pha import CHAN_QC, CHAN_TT


def chan_thu(viec):
    n, s = viec
    kho, _, cham = diem.chia("enron")
    d, that = kho.sample(n, random_state=s), cham[cham.label == 0].text
    m = clone(diem.MAU).fit(d.text, d.label)
    k, _ = tai("enron", n)
    ng = hai_nguong(k["cv"][s], k["y_cv"][s], 20, 20)
    f = lambda t: ap(m.predict_proba(list(t))[:, 1], *ng) == 1
    ngan = (that.str.split().str.len() < 50).to_numpy()
    goc, qc, tt = f(that), f(that + CHAN_QC), f(that + CHAN_TT)
    return n, goc.mean(), (qc & ~goc).sum() / (~goc).sum(), (qc & ~goc & ngan).sum() / (~goc & ngan).sum(), (tt & ~goc).sum() / (~goc).sum()


def ba_nhan(s):
    b = pd.read_csv(diem.SRC / "du_lieu" / "b" / "labels.csv")
    X, y = b.text.to_numpy(), b.label.to_numpy()
    o = {}
    for a, c in StratifiedKFold(4, shuffle=True, random_state=s).split(X, y):
        m = clone(diem.MAU).fit(X[a], y[a])
        cv = cross_val_predict(clone(diem.MAU), X[a], y[a], cv=StratifiedKFold(5, shuffle=True, random_state=0), method="predict_proba")
        L = m.classes_
        P = m.predict_proba(X[c])
        for ten in ("bài 0,85", "chọn theo giá"):
            t = {l: 0.85 if ten == "bài 0,85" else nguong(cv.max(1)[L[cv.argmax(1)] == l], (y[a] != l)[L[cv.argmax(1)] == l], 20) for l in ("file", "act")}
            doan = L[P.argmax(1)]
            nh = np.array([l in t and p >= t[l] for l, p in zip(doan, P.max(1))])
            for l in ("file", "act"):
                e = o.setdefault((ten, l), np.zeros(2))
                e += [(nh & (doan == l)).sum(), (nh & (doan == l) & (y[c] != l)).sum()]
    return o


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(8) as ex:
        a = pd.DataFrame(ex.map(chan_thu, [(n, s) for n in (200, 1000) for s in range(20)]), columns=["n", "nhầm sẵn", "dán quảng cáo", "dán quảng cáo, thư < 50 từ", "dán đoạn trung tính"])
        print(a.groupby("n").agg(lambda v: "{:.1%} ({:.1%}–{:.1%})".format(v.median(), v.min(), v.max())).to_string())
        kq = list(ex.map(ba_nhan, range(20)))
    for ten in ("bài 0,85", "chọn theo giá"):
        f, g = (np.array([k[ten, l] for k in kq]) for l in ("file", "act"))
        n, sai = f[:, 0] + g[:, 0], f[:, 1] + g[:, 1]
        gia = (249 - n + 20 * sai) / 249 * 1000
        print(f"B {ten}: đi nhanh {n.mean() / 249:.1%} (file {f[:, 0].mean():.0f}, sai {f[:, 1].mean():.1f}; act {g[:, 0].mean():.1f}, sai {g[:, 1].mean():.1f}); sai trên đường nhanh {sai.sum() / max(n.sum(), 1):.1%}; giá {gia.mean():.0f} ({gia.min():.0f}–{gia.max():.0f}), đẩy lên hết 1000")
