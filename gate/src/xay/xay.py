"""So các bản gate trên điểm đã lưu bởi diem.py.  python xay.py [--lo sua|cham]"""
import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import expit, logit
from scipy.stats import beta

RA = Path(__file__).resolve().parent.parent / "du_lieu" / "xay"
CO = (200, 500, 1000, 3000)
GIA = {"chung": (20, 20), "lệch": (100, 5)}  # (vứt nhầm thư thường, để lọt spam); đẩy lên = 1


def tai(bo, n):
    return np.load(RA / f"{bo}_{n}.npz"), np.load(RA / f"{bo}_y.npz")


def can_tren(sai, n):
    return 1.0 if n == 0 or sai == n else float(beta.ppf(0.95, sai + 1, n - sai))


def ap(p, ts, tt):
    """ts: ngưỡng của P(spam) để vứt; tt: ngưỡng của P(thường) để giao. Trả 1, 0, hoặc -1 là đẩy lên."""
    r = np.full(p.shape, -1)
    r[(p >= 0.5) & (p >= ts)] = 1
    r[(p < 0.5) & (1 - p >= tt)] = 0
    return r


def do(r, y):
    nhanh = r >= 0
    vut, lot = ((r == 1) & (y == 0)).sum(), ((r == 0) & (y == 1)).sum()
    o = dict(nhanh=nhanh.mean(), n=int(nhanh.sum()), sai=int(vut + lot), vut=int(vut), lot=int(lot))
    for g, (a, b) in GIA.items():
        o[g] = ((~nhanh).sum() + a * vut + b * lot) / len(y) * 1000
    return o


def in_dong(ten, ds, la=None):
    f = lambda k: np.array([d[k] for d in ds], float)
    nh, sai, n = f("nhanh"), f("sai"), f("n")
    q = lambda v: "{:.0f} ({:.0f}–{:.0f})".format(*np.percentile(v, [50, 5, 95]))
    ti = sai.sum() / n.sum() if n.sum() else float("nan")
    print(f"  {ten:26} đi nhanh {q(nh * 100):>14}%  không gì qua {np.mean(n == 0):4.0%}  sai/đường nhanh {ti:6.2%}  sai mỗi lần {q(sai):>12} (vứt {f('vut').mean():.1f} lọt {f('lot').mean():.1f})"
          f"  giá chung {q(f('chung')):>16}  lệch {q(f('lệch')):>17}" + ("" if la is None else f"  câu lạ qua: rỗng {np.mean(la[:, 0] >= 0):.0%}, Việt {np.mean(la[:, 1:] >= 0):.0%}"))


def co_dinh(lo):
    print("=== 1. Ngưỡng cố định, cấu hình của bài")
    for bo in ("enron", "sms"):
        for n in CO:
            k, y = tai(bo, n)
            y = y[lo]
            dung = ((k[lo] >= 0.5) == y).mean(1)
            print(f"{bo} {n} nhãn, {len(dung)} lần: đúng {np.median(dung):.1%} ({np.percentile(dung, 5):.1%}–{np.percentile(dung, 95):.1%}), luôn đoán nhãn đông {max(y.mean(), 1 - y.mean()):.1%}")
            for t in (0.7, 0.85, 0.95):
                in_dong(f"ngưỡng {t}", [do(ap(p, t, t), y) for p in k[lo]], np.array([ap(p, t, t) for p in k["la"]]))


DAI = np.array([0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.0001])


def dai(lo):
    print("\n=== 2. Từng dải confidence: nói bao nhiêu, đúng bao nhiêu (trung bình các lần; cận trên lỗi tính cho một lần cỡ trung bình)")
    for bo in ("enron", "sms"):
        ds = [(f"{n} nhãn", tai(bo, n)[0][lo]) for n in CO]
        y = np.load(RA / f"{bo}_y.npz")
        if lo == "cham":
            ds.append(("Jev", y["jev"][None]))
        for ten, P in ds:
            c, d = np.maximum(P, 1 - P), (P >= 0.5) == y[lo]
            o = []
            for a, b in zip(DAI[:-1], DAI[1:]):
                m = (c >= a) & (c < b)
                if m.sum() == 0:
                    o.append(f"[{a:.2f}] không có")
                    continue
                tb, sai = m.sum() / len(P), (m & ~d).sum() / len(P)
                o.append(f"[{a:.2f}] nói {c[m].mean():.2f} đúng {d[m].mean():.3f} ({tb:.0f} tin, lỗi tới {can_tren(round(sai), max(1, round(tb))):.0%})")
            print(f"{bo:5} {ten:10} " + "; ".join(o))


def nhiet(p, y):
    """Temperature khớp nhất với nhãn để riêng. Chặn ở 0,05 vì không có lỗi nào thì nghiệm chạy về 0."""
    z = logit(np.clip(p, 1e-6, 1 - 1e-6))
    f = lambda lt: np.mean(np.logaddexp(0, -np.where(y == 1, z, -z) / np.exp(lt)))
    return float(np.exp(minimize_scalar(f, bounds=(np.log(0.05), np.log(5)), method="bounded").x))


def nguong(c, sai, gia):
    """Ngưỡng rẻ nhất: dưới ngưỡng trả 1 mỗi tin, trên ngưỡng trả gia mỗi lỗi. Hoà thì lấy ngưỡng cao hơn; 2 = không cho qua."""
    if len(c) == 0:
        return 2.0
    i = np.argsort(-c)
    phi = np.arange(len(c) + 1)[::-1] + np.r_[0, np.cumsum(sai[i])] * gia
    k = int(phi.argmin())
    return 2.0 if k == 0 else float(c[i][k - 1])


def hai_nguong(p, y, a, b):
    s = p >= 0.5
    return nguong(p[s], y[s] == 0, a), nguong(1 - p[~s], y[~s] == 1, b)


def mot_nguong(p, y, a, b):
    s = p >= 0.5
    t = nguong(np.maximum(p, 1 - p), np.where(s, (y == 0) * a, (y == 1) * b), 1)
    return t, t


def tu_quen(bo):
    """Tỉ lệ từ đơn mà gate nhận ra, cho mỗi lần rút nhãn: lô sửa, lô chấm, câu lạ, và sàn lấy từ nhãn để riêng."""
    ra = RA / f"{bo}_phu.npz"
    if not ra.exists():
        from sklearn.feature_extraction.text import CountVectorizer
        from sklearn.model_selection import train_test_split

        import diem
        kho, sua, cham = diem.chia(bo)
        v = CountVectorizer().fit([*kho.text, *sua.text, *cham.text, *diem.LA])
        A = {"kho": v.transform(kho.text), "sua": v.transform(sua.text), "cham": v.transform(cham.text), "la": v.transform(diem.LA)}
        vi_tri = np.arange(len(kho))
        phu = lambda M, tu: (M @ tu) / np.maximum(np.asarray(M.sum(1)).ravel(), 1)
        tu_vung = lambda i: (np.asarray((A["kho"][i] > 0).sum(0)).ravel() >= 2).astype(float)
        o = {}
        for n in CO:
            for s in range(diem.LAP[n]):
                i = kho.assign(i=vi_tri).sample(n, random_state=s).i.to_numpy()
                hoc, rieng = train_test_split(i, test_size=0.25, stratify=kho.label.to_numpy()[i], random_state=42)
                tu = tu_vung(i)
                for k in ("sua", "cham", "la"):
                    o.setdefault(f"{k}_{n}", []).append(phu(A[k], tu))
                o.setdefault(f"san_{n}", []).append(np.quantile(phu(A["kho"][rieng], tu_vung(hoc)), 0.05))
        np.savez_compressed(ra, **{k: np.array(x) for k, x in o.items()})
    return np.load(ra)


def cac_ban(bo, cac_n, lo):
    for _ in (0,):
        phu = tu_quen(bo)
        for n in cac_n:
            k, y = tai(bo, n)
            y, L = y[lo], range(len(k[lo]))
            print(f"{bo} {n} nhãn, {len(L)} lần")
            in_dong("0 bài, 0,85", [do(ap(p, 0.85, 0.85), y) for p in k[lo]], np.array([ap(p, 0.85, 0.85) for p in k["la"]]))
            T = [nhiet(k["giu"][i], k["y_giu"][i]) for i in L]
            t = [expit(logit(0.85) * x) for x in T]
            in_dong("1 temperature", [do(ap(k[lo][i], t[i], t[i]), y) for i in L], np.array([ap(k["la"][i], t[i], t[i]) for i in L]))
            print(f"      temperature {np.median(T):.2f} ({np.percentile(T, 5):.2f}–{np.percentile(T, 95):.2f}), chạm đáy {np.mean(np.array(T) < 0.06):.0%}; tương đương ngưỡng {np.median(t):.2f} ({np.percentile(t, 5):.2f}–{np.percentile(t, 95):.2f})")
            for g, (a, b) in GIA.items():
                ng = [hai_nguong(k["giu"][i], k["y_giu"][i], a, b) for i in L]
                in_dong(f"2 giá {g}, từ 25% riêng", [do(ap(k[lo][i], *ng[i]), y) for i in L])
                ng = [mot_nguong(k["cv"][i], k["y_cv"][i], a, b) for i in L]
                in_dong(f"2 giá {g}, một ngưỡng", [do(ap(k["het_" + lo][i], *ng[i]), y) for i in L])
                ng = [hai_nguong(k["cv"][i], k["y_cv"][i], a, b) for i in L]
                r, rl = [ap(k["het_" + lo][i], *ng[i]) for i in L], np.array([ap(k["het_la"][i], *ng[i]) for i in L])
                in_dong(f"2 giá {g}, hai ngưỡng", [do(x, y) for x in r], rl)
                e = np.array(ng)
                print("      ngưỡng vứt {:.2f} ({:.2f}–{:.2f}), giao {:.2f} ({:.2f}–{:.2f})".format(*np.percentile(e[:, 0], [50, 5, 95]), *np.percentile(e[:, 1], [50, 5, 95])))
                san = phu[f"san_{n}"]
                r = [np.where(phu[f"{lo}_{n}"][i] >= san[i], r[i], -1) for i in L]
                rl = np.array([np.where(phu[f"la_{n}"][i] >= san[i], rl[i], -1) for i in L])
                in_dong(f"3 giá {g}, thêm sàn", [do(x, y) for x in r], rl)
                print(f"      sàn từ quen {np.median(san):.0%}; câu Việt có dấu lọt {np.mean(rl[:, 1:6] >= 0):.0%}, không dấu {np.mean(rl[:, 6:] >= 0):.0%}")


def ece(c, dung):
    k = np.minimum((c * 20).astype(int), 19)
    return sum(abs(c[k == j].sum() - dung[k == j].sum()) for j in range(20)) / len(c)


def them(bo, n, lo):
    k, y = tai(bo, n)
    y, L = y[lo], range(len(k[lo]))
    in_dong("cho qua hết", [do(ap(p, 0, 0), y) for p in k["het_" + lo]])
    truoc, sau, tu, tren, that = [], [], [], [], []
    for i in L:
        p, T = k[lo][i], nhiet(k["giu"][i], k["y_giu"][i])
        q, d = expit(logit(p) / T), (p >= 0.5) == y
        truoc.append(ece(np.maximum(p, 1 - p), d))
        sau.append(ece(np.maximum(q, 1 - q), d))
        ng = hai_nguong(k["cv"][i], k["y_cv"][i], 20, 20)
        a, b = do(ap(k["cv"][i], *ng), k["y_cv"][i]), do(ap(k["het_" + lo][i], *ng), y)
        tu.append(a["sai"] / max(a["n"], 1))
        tren.append(can_tren(a["sai"], a["n"]))
        that.append(b["sai"] / max(b["n"], 1))
    m = lambda v: "{:.1%} ({:.1%}–{:.1%})".format(*np.percentile(v, [50, 5, 95]))
    print(f"      ECE trước {m(truoc)}, sau temperature {m(sau)}, tệ đi {np.mean(np.array(sau) > truoc):.0%}")
    print(f"      bản 2 tự tính sai {m(tu)}, cận trên {m(tren)}; thật {m(that)}, thật vượt cận trên {np.mean(np.array(that) > tren):.0%}")


def mot_phan(viec):
    import contextlib
    import io
    f, *x = viec
    ra = io.StringIO()
    with contextlib.redirect_stdout(ra):
        globals()[f](*x)
    return ra.getvalue()


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--lo", choices=["sua", "cham"], default="sua")
    lo = ap_.parse_args().lo
    from concurrent.futures import ProcessPoolExecutor
    viec = [("co_dinh", lo), ("dai", lo)]
    for bo in ("enron", "sms"):
        tu_quen(bo)
        for n in CO:
            viec += [("cac_ban", bo, (n,), lo), ("them", bo, n, lo)]
    with ProcessPoolExecutor(10) as ex:
        for ra in ex.map(mot_phan, viec):
            print(ra, end="")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
