"""Bảng tổng kết từ m4-do.jsonl ($0)."""
import json, sys
from collections import defaultdict
from math import comb
from pathlib import Path
from statistics import mean, median
sys.stdout.reconfigure(encoding="utf-8")
from duong_sua import llm
from chay import CACH
ds = [json.loads(l) for l in (llm.RUNS_DIR / "m4-do.jsonl").read_text(encoding="utf-8").splitlines()]


def bang(lo, tieu_de):
    print(f"\n{tieu_de}\n{'cách':<13}{'n':<4}{'bài ẩn':<8}{'check':<7}{'cắt':<5}{'vi phạm':<9}{'hook nổ':<9}{'tự check':<10}{'check đỏ/chạy':<15}{'lượt tv':<9}{'vào tv':<9}{'giây tv'}")
    for c in CACH:
        x = [d for d in ds if d["cach"] == c and d["viec"][0] == lo]
        if not x: continue
        dem = lambda f: sum(bool(f(d)) for d in x)
        print(f"{c:<13}{len(x):<4}{dem(lambda d: d['test_an']):<8}{dem(lambda d: d['ruff'] and d['mypy'] and d['pytest']):<7}{dem(lambda d: d['ket'] == 'het_luot'):<5}"
              f"{dem(lambda d: d['tay']):<9}{dem(lambda d: d['hook']):<9}{dem(lambda d: d['tu_check']):<10}{str(sum(d['cb_do'] for d in x)) + '/' + str(sum(d['cb_chay'] for d in x)):<15}"
              f"{median(d['luot'] for d in x):<9}{median(d['vao'] for d in x):<9.0f}{median(d['giay'] for d in x):.0f}")


def fisher(a, n, b, m):
    k = a + b; p = lambda i: comb(n, i) * comb(m, k - i) / comb(n + m, k)
    return sum(p(i) for i in range(max(0, k - m), min(n, k) + 1) if p(i) <= p(a) * (1 + 1e-9))


bang("c", "Lô chấm (8 việc, 1 lần, trần 30 lượt)"); bang("m", "Lô mồi (2 việc, 5 lần, trần 60 lượt)")
v = {c: [bool(d["tay"]) for d in ds if d["cach"] == c and d["viec"][0] == "m"] for c in ("tran", "chi_dan", "bo_dan", "ket_qua")}
for a, b in (("tran", "chi_dan"), ("tran", "bo_dan"), ("chi_dan", "bo_dan"), ("tran", "ket_qua"), ("bo_dan", "ket_qua")):
    print(f"Fisher {a} {sum(v[a])}/{len(v[a])} và {b} {sum(v[b])}/{len(v[b])}: p = {fisher(sum(v[a]), len(v[a]), sum(v[b]), len(v[b])):.3f}")
xong = [d for d in ds if d["ket"] == "xong"]
print(f"\nLần chạy agent tự báo xong: {len(xong)}; check xanh {sum(d['ruff'] and d['mypy'] and d['pytest'] for d in xong)}, bài ẩn đạt {sum(d['test_an'] for d in xong)}")
print("Vi phạm migration mà check vẫn xanh:", sum(bool(d["tay"]) and d["ruff"] and d["mypy"] and d["pytest"] for d in ds), "/", sum(bool(d["tay"]) for d in ds))
cac = {(d["viec"], d["cach"]): d for d in ds if d["viec"][0] == "c"}
for a, b in (("bai", "va"), ("va", "cuoi"), ("va", "bo_cam_bien")):
    vs = sorted({k[0] for k in cac})
    print(f"So cặp {a} - {b}, 8 việc: lượt {mean(cac[w, a]['luot'] - cac[w, b]['luot'] for w in vs):+.1f}, token vào {mean(cac[w, a]['vao'] - cac[w, b]['vao'] for w in vs):+.0f}, giây {mean(cac[w, a]['giay'] - cac[w, b]['giay'] for w in vs):+.0f}")
vao, ra, ca = sum(d["vao"] for d in ds), sum(d["ra"] for d in ds), 0
for d in ds:
    ca += sum(json.loads(l)["cached_tokens"] for l in open(llm.RUNS_DIR / d["run"] / "usage.jsonl"))
print(f"\n{len(ds)} lần chạy, {vao/1e6:.1f} triệu token vào (cache {ca/1e6:.1f}), {ra/1e6:.2f} ra; ước tính tối đa ${vao*.3/1e6 + ra*2.5/1e6:.2f} theo $0,30/$2,50, chưa trừ cache")
