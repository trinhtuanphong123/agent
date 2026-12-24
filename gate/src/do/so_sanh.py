"""3a: classifier, model trong .env và Jev trên cùng các tin; đổi nguồn; ghép gate với model. $0, đọc kết quả đã lưu."""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import f1_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
sys.path[:0] = [str(SRC / "xay")]
import diem  # noqa: E402
from xay import RA, ap, hai_nguong, tai  # noqa: E402

RUNS = SRC.parents[1] / "context" / "src" / "runs"
CO = (200, 500, 1000, 3000)
GIA_TOKEN = (0.30e-6, 2.50e-6)  # gemini-3.5-flash-lite, như module 2
q = lambda v, k=1: "{:.{k}%} ({:.{k}%}–{:.{k}%})".format(*np.percentile(v, [50, 5, 95]), k=k)


def model(bo, duoi=""):
    d = pd.DataFrame(json.loads(x) for x in (RUNS / f"m3-do-{bo}{duoi}.jsonl").read_text(encoding="utf-8").splitlines())
    return d.drop_duplicates("i").set_index("i").sort_index()


def nhan_model(bo):
    """1 spam, 0 ham, -1 không trả lời."""
    return model(bo).nhan.map({"spam": 1, "ham": 0}).fillna(-1).astype(int).to_numpy()


def cung_nguon():
    print("=== A. Cùng nguồn: đúng bao nhiêu trên cùng các tin")
    for bo in ("enron", "sms"):
        f = np.load(RA / f"{bo}_y.npz")
        y, jev, m, d = f["cham"], f["jev"], nhan_model(bo), model(bo)
        cho = lambda r: f"đúng {np.mean(r == y):.1%}, sai {np.sum((r != y) & (r >= 0))} (vứt nhầm {np.sum((r == 1) & (y == 0))}, lọt {np.sum((r == 0) & (y == 1))}), không trả lời {np.sum(r < 0)}"
        print(f"{bo}, {len(y)} tin\n  model   {cho(m)}; ${(d.prompt_tokens.sum() * GIA_TOKEN[0] + d.completion_tokens.sum() * GIA_TOKEN[1]):.3f}, {d.giay.median():.2f} giây/tin; lý do không trả lời {d[d.nhan.isna()].get('ket_thuc', pd.Series(dtype=str)).value_counts().to_dict()}, nhãn thật của chúng {np.bincount(y[m < 0], minlength=2).tolist()}")
        print(f"  Jev     {cho((jev >= 0.5).astype(int))}; AUC {roc_auc_score(y, jev):.4f}")
        for n in CO:
            P = tai(bo, n)[0]["het_cham"]
            dung = ((P >= 0.5) == y).mean(1)
            print(f"  LR {n:5} đúng {q(dung)}, AUC {np.median([roc_auc_score(y, p) for p in P]):.4f}; hơn model ở {np.mean(dung > np.mean(m == y)):.0%} số lần rút, hơn Jev ở {np.mean(dung > np.mean((jev >= .5) == y)):.0%}")


def ghep():
    print("\n=== B. Ghép gate (bản cuối bước 2) với model: hệ thật đúng bao nhiêu")
    for bo in ("enron", "sms"):
        y, m = np.load(RA / f"{bo}_y.npz")["cham"], nhan_model(bo)
        phu = np.load(RA / f"{bo}_phu.npz")
        print(f"{bo}: model một mình đúng {np.mean(m == y):.1%}")
        for n in CO:
            k, _ = tai(bo, n)
            o = []
            for i in range(len(k["het_cham"])):
                r = np.where(phu[f"cham_{n}"][i] >= phu[f"san_{n}"][i], ap(k["het_cham"][i], *hai_nguong(k["cv"][i], k["y_cv"][i], 20, 20)), -1)
                len_ = r < 0
                h = np.where(len_, m, r)
                o.append([len_.mean(), np.mean(h == y), np.mean(m[len_] == y[len_]), np.mean(r[~len_] == y[~len_]), np.mean(m[~len_] == y[~len_])])
            o = np.array(o)
            print(f"  {n:5} nhãn: gọi model {q(o[:, 0], 0)}, cả hệ đúng {q(o[:, 1])}, hơn model một mình ở {np.mean(o[:, 1] > np.mean(m == y)):.0%} lần; trên tin đẩy lên model đúng {q(o[:, 2])}; trên đường nhanh gate đúng {np.median(o[:, 3]):.1%}, model đúng {np.median(o[:, 4]):.1%}")


def doi_mot(viec):
    a, b, n, s = viec
    kho, (_, _, cham) = diem.chia(a)[0], diem.chia(b)
    d = kho.sample(n, random_state=s)
    m = clone(diem.MAU).fit(d.text, d.label)
    p, y = m.predict_proba(cham.text)[:, 1], cham.label.to_numpy()
    k, _ = tai(a, n)
    r = ap(p, *hai_nguong(k["cv"][s], k["y_cv"][s], 20, 20))
    v = m["tfidf"]
    don = {w for w in v.vocabulary_ if " " not in w}
    tach = v.build_tokenizer()
    phu = np.array([np.mean([w in don for w in t]) if (t := tach(x.lower())) else 0 for x in cham.text])
    r3 = np.where(phu >= np.load(RA / f"{a}_phu.npz")[f"san_{n}"][s], r, -1)
    f = lambda r: [np.mean(r >= 0), np.mean(r[r >= 0] != y[r >= 0]) if (r >= 0).any() else np.nan, (np.sum(r < 0) + 20 * np.sum((r >= 0) & (r != y))) / len(y) * 1000]
    c = np.maximum(p, 1 - p)
    return [a, b, n, np.mean((p >= .5) == y), roc_auc_score(y, p), c.mean(), np.maximum(k["het_cham"][s], 1 - k["het_cham"][s]).mean(), *f(r), *f(r3)]


def doi_nguon(ex):
    print("\n=== C. Đổi nguồn: học một nơi, chấm nơi khác (trung vị, 5–95%)")
    d = pd.DataFrame(ex.map(doi_mot, [(a, b, n, s) for a, b in (("enron", "sms"), ("sms", "enron")) for n in (200, 1000, 3000) for s in range(20)]),
                     columns=["học", "chấm", "n", "đúng", "auc", "conf mới", "conf cũ", "nhanh", "sai", "giá", "nhanh sàn", "sai sàn", "giá sàn"])
    for (a, b, n), g in d.groupby(["học", "chấm", "n"], sort=False):
        y = np.load(RA / f"{b}_y.npz")["cham"]
        print(f"{a}->{b} {n}: đúng {q(g['đúng'], 0)} (luôn đoán nhãn đông {max(y.mean(), 1 - y.mean()):.0%}), AUC {g.auc.median():.2f} ({g.auc.min():.2f}–{g.auc.max():.2f}); confidence {g['conf cũ'].median():.2f} -> {g['conf mới'].median():.2f}; "
              f"đi nhanh {q(g.nhanh, 0)} sai {g.sai.median():.0%} giá {g['giá'].median():.0f}; có sàn: đi nhanh {q(g['nhanh sàn'], 0)} sai {g['sai sàn'].median():.0%} giá {g['giá sàn'].median():.0f}")


def b_mot(s):
    b = pd.read_csv(SRC / "du_lieu" / "b" / "labels.csv")
    X, y, r = b.text.to_numpy(), b.label.to_numpy(), np.empty(len(b), object)
    for a, c in StratifiedKFold(4, shuffle=True, random_state=s).split(X, y):
        r[c] = clone(diem.MAU).fit(X[a], y[a]).predict(X[c])
    return r.astype(str)


def ba_nhan(ex):
    print("\n=== D. 249 email ba nhãn của người học")
    y = pd.read_csv(SRC / "du_lieu" / "b" / "labels.csv").label.to_numpy().astype(str)
    L = ["file", "act", "judge"]
    m = model("b").nhan.fillna("khong").to_numpy().astype(str)
    f = lambda r: [np.mean(r == y), f1_score(y, r, labels=L, average="macro"), *recall_score(y, r, labels=L, average=None)]
    print("  model: đúng {:.1%}, macro-F1 {:.2f}, bắt được file {:.0%} act {:.0%} judge {:.0%}".format(*f(m)))
    R = list(ex.map(b_mot, range(20)))
    k = np.array([f(r) for r in R])
    print("  LR (186 nhãn học, 20 lần chia): đúng {:.1%}, macro-F1 {:.2f}, bắt được file {:.0%} act {:.0%} judge {:.0%}".format(*k.mean(0)), f"; đúng thấp-cao {k[:, 0].min():.1%}–{k[:, 0].max():.1%}, F1 {k[:, 1].min():.2f}–{k[:, 1].max():.2f}")
    print(f"  luôn đoán file: {np.mean(y == 'file'):.1%}")
    print("  model, hàng = nhãn của người học:\n" + pd.crosstab(pd.Series(y, name="thật"), pd.Series(m, name="model")).to_string())
    print("  LR lần chia đầu:\n" + pd.crosstab(pd.Series(y, name="thật"), pd.Series(R[0], name="LR")).to_string())


def on_dinh():
    for bo in ("enron", "sms", "b"):
        if (RUNS / f"m3-do-{bo}-lan2.jsonl").exists():
            a, b = model(bo), model(bo, "-lan2")
            i = a.index.intersection(b.index)
            print(f"hỏi lại {bo}: khác nhãn {(a.nhan[i].fillna('-') != b.nhan[i].fillna('-')).sum()}/{len(i)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(10) as ex:
        cung_nguon()
        ghep()
        doi_nguon(ex)
        ba_nhan(ex)
    on_dinh()
