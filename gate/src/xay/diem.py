"""Rút nhãn nhiều lần, học bằng đúng pipeline của bài, lưu xác suất để xay.py so các bản gate. $0."""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline

SRC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SRC / "pha"))
from pha import KHONG_DAU, VIET  # noqa: E402

C, RA = SRC / "du_lieu" / "c", SRC / "du_lieu" / "xay"
LAP = {200: 200, 500: 200, 1000: 80, 3000: 24}
LA = [""] + VIET + KHONG_DAU

# chép cấu hình từ bai_goc/train_gate.py; kiem_cau_hinh() đối chiếu
MAU = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
    ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
])


def kiem_cau_hinh():
    goc = (SRC / "bai_goc" / "train_gate.py").read_text(encoding="utf-8")
    for dong in ('TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)', 'LogisticRegression(max_iter=1000, class_weight="balanced")'):
        assert dong in goc


def doc(ten):
    return pd.DataFrame(json.loads(x) for x in (C / ten).read_text(encoding="utf-8").splitlines() if x.strip())


def chia(bo):
    """Trả về kho, lô sửa, lô chấm. Lô chấm là các tin Jev đã chấm, giữ nguyên thứ tự để so theo cặp."""
    khoa = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())[:60]
    jev = doc(f"jev_generic_{bo}.jsonl")
    if bo == "enron":
        cham, con = doc("enron_test.jsonl"), doc("enron_train.jsonl")
        assert all(khoa(a)[:40] == khoa(b)[:40] for a, b in zip(cham.text, jev.text)) and (cham.label == jev.label).all()
        cham["jev"] = jev.score
    else:
        d = doc("sms_spam.jsonl")
        d["k"] = d.text.map(khoa)
        jev["k"] = jev.text.map(khoa)
        d1, j1 = d.drop_duplicates("k"), jev.drop_duplicates("k")
        cham = j1.merge(d1[["k", "text", "label"]], on="k", suffixes=("_j", ""))
        cham = cham[cham.label == cham.label_j].rename(columns={"score": "jev"})[["text", "label", "jev"]]
        con = d[~d.k.isin(jev.k)][["text", "label"]]
    con = con[con.text.str.strip() != ""].sample(frac=1, random_state=0).reset_index(drop=True)
    sua, kho = con.iloc[:1000], con.iloc[1000:]
    v = TfidfVectorizer(sublinear_tf=True).fit(con.text)
    giong = (v.transform(kho.text) @ v.transform(pd.concat([sua.text, cham.text])).T).max(axis=1).toarray().ravel() >= 0.8
    return kho[~giong].reset_index(drop=True), sua.reset_index(drop=True), cham.reset_index(drop=True)


DL = {}


def mot_lan(viec):
    bo, n, s = viec
    if bo not in DL:
        DL[bo] = chia(bo)
    kho, sua, cham = DL[bo]
    d = kho.sample(n, random_state=s)
    X, y = d.text.to_numpy(), d.label.to_numpy()
    Xh, Xg, yh, yg = train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)
    p = lambda m, t: m.predict_proba(list(t))[:, 1]
    m = clone(MAU).fit(Xh, yh)
    het = clone(MAU).fit(X, y)
    gap = min(5, np.bincount(y).min())
    cv = cross_val_predict(clone(MAU), X, y, cv=StratifiedKFold(gap, shuffle=True, random_state=0), method="predict_proba")[:, 1]
    return dict(giu=p(m, Xg), y_giu=yg, sua=p(m, sua.text), cham=p(m, cham.text), la=p(m, LA),
                cv=cv, y_cv=y, het_sua=p(het, sua.text), het_cham=p(het, cham.text), het_la=p(het, LA))


def main():
    kiem_cau_hinh()
    RA.mkdir(parents=True, exist_ok=True)
    viec = [(b, n, s) for n in sorted(LAP, reverse=True) for b in ("enron", "sms") for s in range(LAP[n])]
    t = time.time()
    with ProcessPoolExecutor(12) as ex:
        kq = list(ex.map(mot_lan, viec))
    gom = {}
    for (b, n, s), k in zip(viec, kq):
        for a, v in k.items():
            gom.setdefault((b, n), {}).setdefault(a, []).append(v)
    for (b, n), k in gom.items():
        np.savez_compressed(RA / f"{b}_{n}.npz", **{a: np.array(v) for a, v in k.items()})
    for b in ("enron", "sms"):
        kho, sua, cham = chia(b)
        np.savez_compressed(RA / f"{b}_y.npz", sua=sua.label, cham=cham.label, jev=cham.jev)
        print(b, "kho", len(kho), "sửa", len(sua), "chấm", len(cham), "tỉ lệ spam", [round(float(x.label.mean()), 3) for x in (kho, sua, cham)])
    print(f"{len(viec)} lần học, {time.time() - t:.0f}s")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
