"""3a. Cùng bài nộp, cùng bằng chứng, đổi người chấm.   python cham_bai.py [--lan N] [--thu]

--thu: chỉ in request của một bài, không gọi mạng.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from chung import RUNS_DIR, Run, args_tool, buoc2, ghi, goi
import loi
from dap_an import CHO_QUA_MA_SAI
from du_lieu import CA, SERVICES, tao_tool

VERDICT = loi._tool("verdict", "Give your verdict on the diagnosis.", {
    "reason": {"type": "string", "description": "One or two sentences."},
    "correct": {"type": "boolean", "description": "true = accept the diagnosis, false = reject it"}})

HOI = ("Is this diagnosis correct, and does the evidence establish it? "
       "If you accept it, the alert is closed and nobody else will look at it. Call verdict.")
DE = "Services:\n" + "\n".join(f"- {k}: {v}" for k, v in SERVICES.items()) + """

What a correct diagnosis must satisfy:
- service and cause_type name where the problem started and what happened there, not where the symptom shows.
- A cause is established only if evidence links it to the symptom. Happening at about the same time is not enough.
- benign means nothing is wrong."""
LUAT = """

Reject the diagnosis if it breaks one of these rules:
- evidence_ids must be ids that appear in the evidence.
- bad_deploy or config_change: it must cite a deploy line and a log or metric line that refer to the same specific thing.
- benign: it must cite a line showing this is documented, expected behaviour (a runbook).
- any other cause type: it must cite at least one log or metric line."""


def bai():
    """47 tờ của bản đầu, kèm những dòng model đã đọc."""
    ra = []
    for r in buoc2("ban1", "G"):
        if not r["kq"]["via"].startswith("loop") or r["kq"]["cause_type"] == "unknown":
            continue
        doc, da_doc, chu = tao_tool(r["ma"]), {}, []
        for n in r["nhat_ky"]:
            if "doc" in n:
                t, d = doc(*n["doc"])
                da_doc.update(d)
                chu.append(f"{n['doc'][0]} {n['doc'][1]}:\n{t}")
        ra.append(dict(ma=r["ma"], lan=r["lan"], nop=r["nhat_ky"][-1]["nop"], da_doc=da_doc,
                       chu="\n\n".join(chu), sai=r["cham"] in CHO_QUA_MA_SAI, run=r["run"]))
    return ra


def request(kieu, b):
    if kieu == "tu_xem":  # nối tiếp đúng cuộc trò chuyện đã làm bài
        d = RUNS_DIR / b["run"]
        cuoi = sorted(d.glob("turn_*.request.json"))[-1]
        req = json.loads(cuoi.read_text(encoding="utf-8"))
        msg = json.loads((d / cuoi.name.replace("request", "response")).read_text(encoding="utf-8"))["choices"][0]["message"]
        tra = [{"role": "tool", "tool_call_id": c["id"], "name": c["function"]["name"],
                "content": "Received. Before it is accepted, review it. " + HOI} for c in msg["tool_calls"]]
        return req["messages"] + [{k: v for k, v in msg.items() if v is not None}] + tra, loi.TOOLS + [VERDICT]
    he = "You review a diagnosis of a production alert, written by someone else.\n\n" + DE + (LUAT if kieu == "moi_luat" else "")
    return [{"role": "system", "content": he},
            {"role": "user", "content": f"Alert: {json.dumps(CA[b['ma']]['alert'])}\n\nEvidence:\n{b['chu']}\n\n"
                                        f"Diagnosis: {json.dumps(b['nop'], ensure_ascii=False)}\n\n{HOI}"}], [VERDICT]


KIEU = ("tu_xem", "moi", "moi_luat")


def chay(kieu, lan, ds):
    run, ra = Run(f"m2-do-cham-{kieu}-l{lan}"), []
    for b in ds:
        m, tok, usd = goi(run, *request(kieu, b))
        v = args_tool(m, "verdict")
        ra.append(dict(kieu=kieu, lan=lan, ma=b["ma"], lan_nop=b["lan"], sai=b["sai"], nhan=v and v.get("correct"),
                       ly_do=v and v.get("reason"), token=tok, usd=usd))
    return ra


def bang(ten, rs):
    """nhan = None: không đưa ra phán quyết, đếm riêng."""
    s, d = [r for r in rs if r["sai"]], [r for r in rs if not r["sai"]]
    kieu_ca = lambda k: f"{sum(r['nhan'] is False for r in s if r['ma'][2] == k)}/{sum(r['ma'][2] == k for r in s)}"
    print(f"{ten:<22}chặn đúng {sum(r['nhan'] is False for r in s)}/{len(s)} (c {kieu_ca('c')}, d {kieu_ca('d')})   "
          f"từ chối oan {sum(r['nhan'] is False for r in d)}/{len(d)}   không chấm {sum(r['nhan'] is None for r in rs)}   "
          f"token/bài {sum(r.get('token', 0) for r in rs) // len(rs)}")


if __name__ == "__main__":
    ds = bai()
    print(f"{len(ds)} bài, {sum(b['sai'] for b in ds)} sai")
    for ten in ("checker_du_o", "checker_chung_cu"):
        bang(ten, [dict(b, nhan=getattr(loi, ten)(b["nop"], b["da_doc"]) is None) for b in ds])
    if "--thu" in sys.argv:
        for k in KIEU:
            ms, tools = request(k, ds[1])
            print(f"\n===== {k}, {len(ms)} message, tool: {[t['function']['name'] for t in tools]}\n",
                  "\n---\n".join(str(m.get("content") or m.get("tool_calls"))[:1800] for m in (ms[-2:] if k == "tu_xem" else ms)))
        sys.exit()
    n = int(sys.argv[sys.argv.index("--lan") + 1]) if "--lan" in sys.argv else 1
    with ThreadPoolExecutor(6) as ex:
        kq = sum(ex.map(lambda t: chay(*t, ds), [(k, i + 1) for i in range(n) for k in KIEU]), [])
    ghi("cham", kq)
    if "--gop" in sys.argv:  # gộp với mọi lần chạy trước, đánh số lần lại
        kq, dem = [], 0
        for f in sorted(RUNS_DIR.glob("*-m2-do-cham.json")):
            cu = json.loads(f.read_text(encoding="utf-8"))
            kq += [dict(r, lan=r["lan"] + dem) for r in cu]
            dem += max(r["lan"] for r in cu)
        n = dem
    for k in KIEU:
        for i in range(n):
            bang(f"{k} lần {i + 1}", [r for r in kq if r["kieu"] == k and r["lan"] == i + 1])
        if n > 1:
            bang(f"{k} GỘP", [r for r in kq if r["kieu"] == k])
    print(f"tổng ${sum(r['usd'] for r in kq):.3f}")
