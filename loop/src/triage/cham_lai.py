"""Đem một checker chấm lại bộ kết quả đã có. Cùng bài nộp, chỉ đổi người chấm. $0.

    python cham_lai.py ban1 F
"""
import json
import sys

import loi
from chay import RUNS_DIR
from dap_an import CHO_QUA_MA_SAI
from du_lieu import tao_tool

if __name__ == "__main__":
    f = max((f for f in RUNS_DIR.glob(f"*-m2-{sys.argv[1]}-{sys.argv[2]}-tong.json")
             if len(json.loads(f.read_text(encoding="utf-8"))) >= 20))   # bỏ các lần chạy thử vài ca
    ds = json.loads(f.read_text(encoding="utf-8"))
    print(f.name)
    for ten in ("checker_du_o", "checker_ma_that", "checker_chung_cu"):
        chan, oan, n_sai, n_dung = [], [], 0, 0
        for r in ds:
            if not r["kq"]["via"].startswith("loop"):
                continue
            da_doc, doc = {}, tao_tool(r["ma"])
            for n in r["nhat_ky"]:
                if "doc" in n:
                    da_doc.update(doc(*n["doc"])[1])
            tu_choi = getattr(loi, ten)(r["nhat_ky"][-1]["nop"], da_doc)
            sai = r["cham"] in CHO_QUA_MA_SAI
            n_sai += sai
            n_dung += not sai
            if tu_choi:
                (chan if sai else oan).append(r["ma"])
        print(f"{ten:<18} chặn đúng {len(chan)}/{n_sai} {chan}   từ chối oan {len(oan)}/{n_dung} {oan}")
