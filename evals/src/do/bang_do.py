"""Mọi bảng của bước 3.  python bang_do.py [-v]    $0, đọc phán quyết đã lưu.

Có nhan.txt (dòng "NHAN 1:du 2:khong ...") thì so thêm: nhãn người với đáp án, và judge với nhãn người.
-v in mã ca của lô H: đừng chạy trước khi người học gắn nhãn xong.
"""
import json
import re
import sys
from itertools import combinations
from math import comb

from cham import RUNS_DIR, bai
import loi  # noqa: E402  (cham đã thêm đường dẫn)
from tao_nhan import HERE


def doc(mau):
    ra = {}
    for f in sorted(RUNS_DIR.glob(mau)):
        for r in json.loads(f.read_text(encoding="utf-8")):
            ra.setdefault(r["kieu"], {}).setdefault(r["run"], []).append(r["nhan"])
    return ra


def khoang(k, n):
    """Clopper-Pearson 95%, tìm bằng chia đôi."""
    def tim(f):
        a, b = 0.0, 1.0
        for _ in range(50):
            m = (a + b) / 2
            a, b = (m, b) if f(m) else (a, m)
        return a
    duoi = lambda p, i, j: sum(comb(n, x) * p**x * (1 - p)**(n - x) for x in range(i, j + 1))
    return (0.0 if k == 0 else tim(lambda p: duoi(p, k, n) < .025), 1.0 if k == n else tim(lambda p: duoi(p, 0, k) > .025))


def dong(ten, chan, sai, dung):
    b, o = sum(chan[r] for r in sai), sum(chan[r] for r in dung)
    kb, ko = khoang(b, len(sai)), khoang(o, len(dung))
    print(f"  {ten:<18}bắt {b}/{len(sai)} ({kb[0]:.0%}-{kb[1]:.0%})   oan {o}/{len(dung)} ({ko[0]:.0%}-{ko[1]:.0%})   khớp {(b + len(dung) - o) / (len(sai) + len(dung)):.0%}")


def nguoi():
    f = HERE / "nhan.txt"
    if not f.exists():
        return {}
    n = dict(re.findall(r"(\d+):(\w+)", f.read_text(encoding="utf-8")))
    return {(k["lo"], k["run"]): n[str(k["so"])] for k in json.loads((HERE / "khoa.json").read_text(encoding="utf-8")) if str(k["so"]) in n}


if __name__ == "__main__":
    nhan = nguoi()
    for lo, mau in (("sua", "*-m5-judge-sua-*.json"), ("H", "*-m5-judge-H.json"), ("khoe", "*-m5-judge-khoe-*.json")):
        ds, pq = bai(lo), doc(mau)
        if not pq:
            print(f"lô {lo}: chưa chấm")
            continue
        # nhiều lần chấm thì lấy đa số
        chan = {k: {r: sum(x is False for x in v) * 2 > len(v) for r, v in d.items()} for k, d in pq.items()}
        chan["code"] = {b["run"]: loi.checker_chung_cu(b["nop"], b["da_doc"]) is not None for b in ds}
        cuoi = "v4"
        chan["code hoặc judge"] = {r: chan["code"][r] or chan[cuoi][r] for r in chan["code"]}
        sai, dung = [b["run"] for b in ds if b["sai"]], [b["run"] for b in ds if not b["sai"]]
        print(f"\nlô {lo}: {len(ds)} bài từ {len({b['ma'] for b in ds})} cảnh báo, so với đáp án của Claude")
        for k in sorted(chan, key=lambda k: (len(k), k)):
            dong(k, chan[k], sai, dung)
        for a, b in combinations([k for k in ("cu", cuoi, "code") if k in chan], 2):
            f = lambda x, y, tap: sum(chan[x][r] and not chan[y][r] for r in tap)
            print(f"  theo cặp, bài sai: chỉ {a} bắt {f(a, b, sai)}, chỉ {b} bắt {f(b, a, sai)}; bài đúng: chỉ {a} oan {f(a, b, dung)}, chỉ {b} oan {f(b, a, dung)}")
        if "-v" in sys.argv:
            for b in ds:
                if chan[cuoi][b["run"]] != b["sai"] or chan["code"][b["run"]] != b["sai"]:
                    print("   ", b["ma"], "sai" if b["sai"] else "đúng", "judge chặn" if chan[cuoi][b["run"]] else "judge nhận", "code chặn" if chan["code"][b["run"]] else "code nhận")
        co = [b for b in ds if (lo, b["run"]) in nhan]
        if co:
            n = lambda b: nhan[(lo, b["run"])]
            ro = [b for b in co if n(b) in ("du", "khong")]
            print(f"  nhãn người: {len(co)} bài, không chắc {sum(n(b) == 'chua' for b in co)}, lệch đáp án {sum((n(b) == 'khong') != b['sai'] for b in ro)}/{len(ro)}")
            for k in ("cu", cuoi, "code"):
                dong(k + " vs người", chan[k], [b["run"] for b in ro if n(b) == "khong"], [b["run"] for b in ro if n(b) == "du"])
        elif lo == "H":
            print("  nhãn người: chưa có")
        if lo == "sua":   # mốc 8/10 áp vào chính 10 bài đầu của trang nhãn
            muoi = [k["run"] for k in json.loads((HERE / "khoa.json").read_text(encoding="utf-8")) if k["lo"] == "sua"]
            print("  10 bài đầu trang nhãn, số khớp đáp án:", {k: sum(chan[k][r] == (r in sai) for r in muoi) for k in chan})
