"""Chạy một lô với model thật, chấm sau khi cả lô xong.

    python chay.py ban1 F [--lan 3]        # bản đầu trên lô sửa
    python chay.py ban1 F --chi F-b1,F-c1  # vài ca
    python chay.py --xem ban1 F-c1         # diễn biến một ca ở lần chạy mới nhất

Request/response: context/src/runs/<giờ>-m2-<bản>-<mã>/ ; bảng tổng: runs/<giờ>-m2-<bản>-<lô>-tong.json
"""
import collections
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "context" / "src"))
import loi  # noqa: E402
from dap_an import CHO_QUA_MA_SAI, cham  # noqa: E402
from du_lieu import CA, lo, tao_tool  # noqa: E402
from lab3_experiments.common import Pacer, estimate_tokens  # noqa: E402
from llm import RUNS_DIR, LLMError, Run, get_config, normalize_usage  # noqa: E402

# USD mỗi token (vào, ra gồm cả thinking). Tra 24/12/2026: ai.google.dev/gemini-api/docs/pricing, Paid Tier.
GIA = {"gemini-3.5-flash-lite": (0.30e-6, 2.50e-6)}

BAN = {
    "ban1": {},
    "ban2": dict(checker=loi.checker_ma_that),
    "ban3": dict(checker=loi.checker_chung_cu),
    "ban4": dict(checker=loi.checker_chung_cu, noi_ly_do=True),
}
KHOA = threading.Lock()


def chay_ca(ban, ma, pacer, lan=1):
    token, nk, hong = collections.Counter(), [], []
    gia_vao, gia_ra = GIA[get_config()["model"]]
    run = None

    def hoi(messages):
        nonlocal run
        run = run or Run(f"m2-{ban}-{ma}-l{lan}")
        est = estimate_tokens(messages) + 700
        with KHOA:
            pacer.wait(est)
        try:
            resp = run.chat(messages, tools=loi.TOOLS, max_tokens=2000)
        except LLMError as e:
            hong.append(str(e))
            raise
        u = normalize_usage(resp.get("usage"))
        with KHOA:
            pacer.record(u["prompt_tokens"], est)
        token.update(goi=1, vao=u["prompt_tokens"], ra=u["completion_tokens"])
        return resp["choices"][0]["message"], u["prompt_tokens"] * gia_vao + u["completion_tokens"] * gia_ra

    kq = loi.triage(CA[ma]["alert"], hoi, tao_tool(ma), nhat_ky=nk, **BAN[ban])
    if hong:  # khi vận hành thì về fallback; khi thí nghiệm thì số đo hỏng, phải dừng
        raise SystemExit(f"Nhà cung cấp lỗi ở {ma}, dừng cả lô: {hong[0][:500]}")
    return {"ma": ma, "lan": lan, "kq": kq, "token": dict(token), "usd": token["vao"] * gia_vao + token["ra"] * gia_ra,
            "nhat_ky": nk, "run": run.dir.name if run else None}


def in_bang(ds):
    for r in ds:
        r["cham"] = cham(r["ma"], r["kq"])
    print(f"{'ca':<6}{'chấm':<14}{'lối ra':<26}{'gọi':<4}{'token':>7}  kết luận")
    for r in ds:
        k, t = r["kq"], r["token"]
        print(f"{r['ma']:<6}{r['cham']:<14}{k['via'][:25]:<26}{t.get('goi', 0):<4}{t.get('vao', 0) + t.get('ra', 0):>7}  "
              f"{k.get('service', '')} / {k.get('cause_type', '')}")
    dem = collections.Counter(r["cham"] for r in ds)
    qua = [r for r in ds if r["kq"]["via"].startswith("loop")]
    sai = [r for r in qua if r["cham"] in CHO_QUA_MA_SAI]
    print(f"\nChecker cho qua {len(qua)}, trong đó sai {len(sai)}: {', '.join(r['ma'] for r in sai)}")
    print("Chấm:", dict(dem))
    print("Lối ra:", dict(collections.Counter(r["kq"]["via"].split(",")[0][:30] for r in ds)))
    if loi_code := [r["ma"] for r in ds if "fallback: lỗi" in r["kq"]["via"]]:
        print("!! fallback vì exception, xem lại code:", loi_code)
    trong_loop = [r for r in ds if r["token"]]
    tok = [r["token"]["vao"] + r["token"]["ra"] for r in trong_loop]
    print(f"Token mỗi ca vào loop: TB {sum(tok) // max(len(tok), 1)}, max {max(tok, default=0)}; "
          f"tiền quy đổi: ${sum(r['usd'] for r in ds):.4f}, ca đắt nhất ${max((r['usd'] for r in ds), default=0):.4f}")


def main():
    if sys.argv[1] == "--xem":
        for f in sorted(RUNS_DIR.glob(f"*-m2-{sys.argv[2]}-*tong.json"), reverse=True):
            for r in json.loads(f.read_text(encoding="utf-8")):
                if r["ma"] == sys.argv[3]:
                    print(f.name, CA[r["ma"]]["alert"])
                    for n in r["nhat_ky"]:
                        print("  ", json.dumps(n, ensure_ascii=False))
                    return print("  =>", r["cham"], r["kq"]["via"])
        raise SystemExit("không thấy")
    ban, chu = sys.argv[1], sys.argv[2]
    ds_ma = sys.argv[4].split(",") if "--chi" in sys.argv else lo(chu)
    so_lan = int(sys.argv[sys.argv.index("--lan") + 1]) if "--lan" in sys.argv else 1
    pacer, t0 = Pacer(), time.time()
    with ThreadPoolExecutor(4) as ex:
        viec = [ex.submit(chay_ca, ban, m, pacer, i + 1) for i in range(so_lan) for m in ds_ma]
        try:
            ds = [v.result() for v in viec]
        except BaseException:
            ex.shutdown(cancel_futures=True)
            raise
    print(f"{time.time() - t0:.0f}s   {ban}, lô {chu}, {get_config()['model']}\n")
    for i in range(so_lan):
        print(f"\n--- lần {i + 1}")
        in_bang([r for r in ds if r["lan"] == i + 1])
    f = RUNS_DIR / f"{datetime.now():%Y%m%d-%H%M%S}-m2-{ban}-{chu}-tong.json"
    f.write_text(json.dumps(ds, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
