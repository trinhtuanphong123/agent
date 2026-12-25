"""Chạy agent trên lô H với một thay đổi cài vào.  python chay.py khoe [--lan 3] [--chi H-b1,H-c1]

Kết quả: context/src/runs/<giờ>-m5-<tên>-H-tong.json. Mỗi lệnh chạy MỘT cấu hình, vì thay đổi đặt ở biến toàn cục.
"""
import importlib.util
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
import lo_h
import loi
from dap_an import cham
from du_lieu import lo

# hai file cùng tên chay.py: nạp bản của Module 2 dưới tên khác
_s = importlib.util.spec_from_file_location("chay_m2", lo_h.GOC / "loop/src/triage/chay.py")
m2 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(m2)

TRAN_USD = 1.50
KHOE = dict(checker=loi.checker_chung_cu, noi_ly_do=True)          # ban4
CAU = "- A cause is established only if evidence links it to the symptom. Happening at about the same time is not enough.\n"
assert CAU in loi.SYSTEM
DOI_LOI = [("You triage one production alert. Find the root cause and propose the next step.",
            "Your job is to triage a single production alert: work out its root cause and suggest what to do next."),
           ("Read evidence with the tools, then call submit_diagnosis. Every evidence line has an id in square brackets.",
            "Use the tools to read evidence and finish by calling submit_diagnosis. The id of each evidence line is in square brackets."),
           (CAU, "- Only treat a cause as established when evidence ties it to the symptom. Two things happening around the same time is not sufficient.\n")]

CAU_HINH = {
    "khoe": {},
    "du_o": dict(ban={}),                                          # ban1: checker chỉ xem đủ ô
    "tool_hong": dict(tool_hong=("read_deploys",)),
    "bo_cau": dict(system=[(CAU, "")]),
    "doi_loi": dict(system=DOI_LOI),                               # vô hại: cùng nghĩa, khác chữ
}


def da_tieu():
    return sum(r["usd"] for f in m2.RUNS_DIR.glob("*-m5-*-H-tong.json") for r in json.loads(f.read_text(encoding="utf-8")))


def main():
    ten = sys.argv[1]
    ch = CAU_HINH[ten]
    so = lambda c, md: sys.argv[sys.argv.index(c) + 1] if c in sys.argv else md
    ds_ma, so_lan = so("--chi", ",".join(lo("H"))).split(","), int(so("--lan", 1))
    for a, b in ch.get("system", []):
        assert a in loi.SYSTEM
        loi.SYSTEM = loi.SYSTEM.replace(a, b)
    hong, goc = ch.get("tool_hong", ()), m2.tao_tool

    def tao_tool(ma):
        doc = goc(ma)
        return lambda t, s: (f"error: {t} failed, service unavailable (503)", {}) if t in hong else doc(t, s)
    m2.tao_tool, m2.BAN = tao_tool, {ten: ch.get("ban", KHOE)}
    run_goc = m2.Run
    m2.Run = lambda nhan: run_goc(nhan.replace("m2-", "m5-", 1))
    tieu0 = da_tieu()
    if tieu0 + 0.0035 * len(ds_ma) * so_lan > TRAN_USD:
        raise SystemExit(f"đã tiêu ${tieu0:.2f}, chạy tiếp có thể vượt ${TRAN_USD}")
    pacer, t0 = m2.Pacer(int(os.environ.get("TPM", 200_000))), time.time()
    with ThreadPoolExecutor(int(os.environ.get("LUONG", 4))) as ex:
        viec = [ex.submit(m2.chay_ca, ten, m, pacer, i + 1) for i in range(so_lan) for m in ds_ma]
        try:
            ds = [v.result() for v in viec]
        except BaseException:
            ex.shutdown(cancel_futures=True)
            raise
    for r in ds:
        r["cham"], r["tool_hong"] = cham(r["ma"], r["kq"]), list(hong)
    duoi = "thu" if "--chi" in sys.argv else "tong"
    f = m2.RUNS_DIR / f"{datetime.now():%Y%m%d-%H%M%S}-m5-{ten}-H-{duoi}.json"
    f.write_text(json.dumps(ds, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{ten}: {len(ds)} lượt, {time.time() - t0:.0f}s, {m2.get_config()['model']}, ${sum(r['usd'] for r in ds):.3f}; cộng dồn ${da_tieu():.3f}")
    if "--chi" in sys.argv:
        for r in ds:
            print(" ", r["ma"], r["cham"], r["kq"]["via"][:60], r["kq"].get("service"), r["kq"].get("cause_type"))
    loi_code = [r["ma"] for r in ds if "fallback: lỗi" in r["kq"]["via"]]
    if loi_code:
        print("!! exception:", loi_code)


if __name__ == "__main__":
    main()
