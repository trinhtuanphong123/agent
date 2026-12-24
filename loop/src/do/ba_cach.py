"""3b. Ba cấu trúc trên cùng một lô.   python ba_cach.py F|G [--lan N]

F chỉ chạy "một lời gọi", để bắt lỗi code trước khi đụng lô chấm.
"""
import collections
import sys
from concurrent.futures import ThreadPoolExecutor

from chung import Run, args_tool, buoc2, ghi, goi
import loi
from chay import BAN
from dap_an import cham
from du_lieu import CA, bang_chung, lo, tao_tool

NOP = [t for t in loi.TOOLS if t["function"]["name"] == "submit_diagnosis"]
CU = "Read evidence with the tools, then call submit_diagnosis."
assert CU in loi.SYSTEM
SYSTEM_1 = loi.SYSTEM.replace(CU, "All available evidence is below. Call submit_diagnosis.")


def mot_loi_goi(ma, run):
    bc = bang_chung(ma)
    chu = "\n\n".join(f"{loai} {svc}:\n" + "\n".join(f"[{i}] {d}" for i, d in dong) for (loai, svc), dong in bc.items())
    m, tok, usd = goi(run, [{"role": "system", "content": SYSTEM_1},
                            {"role": "user", "content": f"Alert: {loi.json.dumps(CA[ma]['alert'])}\n\nEvidence:\n{chu}"}], NOP)
    d = args_tool(m, "submit_diagnosis") or {}
    moi = {i: t for dong in bc.values() for i, t in dong}
    qua = {**d, "via": "one call"} if d.get("cause_type") not in (None, "unknown") else loi.fallback("model nói không biết")
    kq2 = qua if qua["via"].startswith("fallback") or loi.checker_chung_cu(d, moi) is None else loi.fallback("checker từ chối")
    return dict(ma=ma, nop=d, token=tok, usd=usd, goi=1, kq=qua, kq_checker=kq2)


def chi_loop(ma, lan):
    """Bỏ bộ lọc: đưa thẳng vào loop của bản cuối."""
    run, t = Run(f"m2-do-loop-{ma}-l{lan}"), collections.Counter()

    def hoi(ms):
        m, tok, usd = goi(run, ms, loi.TOOLS)
        t.update(token=tok, usd=usd, goi=1)
        return m, usd
    kq = loi._loop(CA[ma]["alert"], hoi, tao_tool(ma), BAN["ban4"]["checker"], True, loi.MAX_TURNS, loi.BUDGET_USD, [])
    return dict(ma=ma, lan=lan, kq=kq, **t)


def bang(ten, ds, tay_khong=False):
    dem = collections.Counter()
    for r in ds:
        c = cham(r["ma"], r["kq"])
        if r["kq"]["via"].startswith("fallback"):
            c = "TAY KHÔNG" if tay_khong else ("người, đúng" if c == "đúng: người" else "người, thừa")
        dem[c] += 1
    n = len(ds)
    print(f"{ten:<26}n={n}  " + "  ".join(f"{k} {dem[k]}" for k in
          ("đúng", "người, đúng", "người, thừa", "SAI", "BỎ SÓT", "NHÚN VAI", "TAY KHÔNG")) +
          f"  | gọi/ca {sum(r['goi'] for r in ds) / n:.1f}  token/ca {sum(r['token'] for r in ds) // n}  $/1000 ca {1000 * sum(r['usd'] for r in ds) / n:.2f}")
    return dem


if __name__ == "__main__":
    chu = sys.argv[1]
    n = int(sys.argv[sys.argv.index("--lan") + 1]) if "--lan" in sys.argv else 1

    def viec(t):
        k, i, ma = t
        if k == "loop":
            return [chi_loop(ma, i)]
        run = Run(f"m2-do-motloi-{chu}-l{i}")
        return [dict(mot_loi_goi(m, run), lan=i) for m in lo(chu)]
    ts = [("mot", i + 1, None) for i in range(n)]
    if chu == "G":
        ts += [("loop", i + 1, m) for i in range(n) for m in lo("G") if loi.bo_loc(CA[m]["alert"])]
    with ThreadPoolExecutor(4) as ex:
        kq = list(ex.map(viec, ts))
    mot = sum((k for t, k in zip(ts, kq) if t[0] == "mot"), [])
    loop_a = sum((k for t, k in zip(ts, kq) if t[0] == "loop"), [])
    ghi(f"bacach-{chu}", {"mot": mot, "loop_a": loop_a})
    bang("Một lời gọi", mot)
    bang(" + checker, fallback", [dict(r, kq=r["kq_checker"]) for r in mot])
    # giữ nguyên bộ lọc, checker, fallback; chỉ thay loop bằng một lời gọi
    bang("Bộ lọc + một lời gọi + ...", [dict(r, kq=v, goi=0, token=0, usd=0) if (v := loi.bo_loc(CA[r["ma"]]["alert"]))
                                         else dict(r, kq=r["kq_checker"]) for r in mot])
    if chu == "F" or "-v" in sys.argv:
        for r in mot:
            print(" ", r["ma"], cham(r["ma"], r["kq"]), "|", cham(r["ma"], r["kq_checker"]), r["kq_checker"]["via"], r["nop"].get("service"), r["nop"].get("cause_type"))
    if chu == "G":
        ba = [dict(ma=r["ma"], kq=r["kq"], goi=r["token"].get("goi", 0), usd=r["usd"],
                   token=r["token"].get("vao", 0) + r["token"].get("ra", 0)) for r in buoc2("ban4", "G")]
        loc = {r["ma"] for r in ba if r["kq"]["via"] == "filter"}
        bang("Chỉ loop", [r for r in ba if r["ma"] not in loc] + loop_a, tay_khong=True)
        bang("Ba lớp", ba)
        bang("(4 ca vặt, chỉ loop)", loop_a, tay_khong=True)
