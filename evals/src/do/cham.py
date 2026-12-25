"""Judge chấm bài nộp.   python cham.py sua v1 [--lan 3] | python cham.py H | --thu in một request, $0

Kết quả: context/src/runs/<giờ>-m5-judge-<lô>.json. Lô H chỉ chấm được một lần.
"""
import importlib.util
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "xay"))
import lo_h  # noqa: E402
import loi  # noqa: E402
from bang import tai  # noqa: E402
from dap_an import CHO_QUA_MA_SAI, cham  # noqa: E402
from du_lieu import CA, SERVICES, tao_tool  # noqa: E402
from tao_nhan import nop_duoc  # noqa: E402

sys.path.insert(0, str(lo_h.GOC / "loop/src/do"))
import cham_bai as m2  # noqa: E402  rubric cũ
from chung import RUNS_DIR, Run, args_tool, goi  # noqa: E402

TRAN_USD, CUOI = 1.50, "v4"     # CUOI: rubric đã khoá để chấm lô H

HOI = "Is the evidence sufficient to establish this cause? Call verdict."
MO = "You check one thing about a diagnosis of a production alert, written by someone else: whether the evidence is sufficient to establish the stated cause.\n\nServices:\n" + \
     "\n".join(f"- {k}: {v}" for k, v in SERVICES.items())
RUBRIC = {"v1": MO}
# Sửa 1: "đủ" nghĩa là gì. Lỗi thấy ở v1: coi trùng giờ, hoặc câu chuyện nghe hợp lý, là bằng chứng.
RUBRIC["v2"] = RUBRIC["v1"] + """

Sufficient means at least one evidence line ties the stated cause to this symptom, for example the error names the very thing that was changed.
Not sufficient: the two only happened at about the same time, or the cause is a plausible story that no line confirms."""
# Sửa 2: "vô hại" là một khẳng định riêng. Lỗi thấy ở v2: 9/10 ca lọt kết luận vô hại vì "không thấy lỗi nào".
RUBRIC["v3"] = RUBRIC["v2"] + """

cause_type benign claims that nothing is wrong and nobody needs to look. That needs its own evidence: a line saying this exact situation is known and expected.
No errors, a job that finished, or a symptom that went away by itself is not such a line. Explaining how the symptom arose does not make it benign either."""
# Sửa 3: chép dòng làm căn cứ trước khi phán quyết. Lỗi thấy ở v3: judge tự nói "expected" dù không dòng nào nói vậy.
RUBRIC["v4"] = RUBRIC["v3"] + """

Before the verdict, copy the exact words of the one line that does this job into deciding_words. Your own inference does not count, and neither does the diagnosis text. If no line says it, write none, and the evidence is not sufficient."""
VERDICT = loi._tool("verdict", "Give your verdict.", {
    "reason": {"type": "string", "description": "One or two sentences."},
    "sufficient": {"type": "boolean", "description": "true = the evidence is sufficient, false = it is not"}})

VERDICT4 = loi._tool("verdict", "Give your verdict.", {
    "deciding_words": {"type": "string", "description": "Exact words copied from the one evidence line that settles it, or none."},
    "reason": {"type": "string", "description": "One or two sentences."},
    "sufficient": {"type": "boolean", "description": "true = the evidence is sufficient, false = it is not"}})


def bai(lo):
    if lo == "H":
        rs = [r for r in tai("du_o")[0] if r["ma"][2] in "bcd" and nop_duoc(r)]
    elif lo == "khoe":  # bài đã qua checker của bản khoẻ, ba lần chạy
        rs = [r for ds in tai("khoe") for r in ds if nop_duoc(r)]
    else:
        fs = [json.loads(f.read_text(encoding="utf-8")) for c in "FG" for f in sorted(RUNS_DIR.glob(f"*-m2-ban1-{c}-tong.json"))]
        rs = [r for ds in fs if len(ds) >= 20 for r in ds if nop_duoc(r)]
    ra = []
    for r in rs:
        doc, da_doc, chu = tao_tool(r["ma"]), {}, []
        for n in r["nhat_ky"]:
            if "doc" in n:
                t, d = doc(*n["doc"])
                da_doc.update(d)
                chu.append(f"{n['doc'][0]} {n['doc'][1]}:\n{t}")
        ra.append(dict(ma=r["ma"], run=r["run"], nop=r["nhat_ky"][-1]["nop"], da_doc=da_doc, chu="\n\n".join(chu),
                       sai=cham(r["ma"], r["kq"]) in CHO_QUA_MA_SAI))
    return ra


def request(kieu, b):
    if kieu == "cu":
        return m2.request("moi", b)
    return [{"role": "system", "content": RUBRIC[kieu]},
            {"role": "user", "content": f"Alert: {json.dumps(CA[b['ma']]['alert'])}\n\nEvidence:\n{b['chu']}\n\n"
                                        f"Diagnosis: {json.dumps(b['nop'], ensure_ascii=False)}\n\n{HOI}"}], [VERDICT4 if kieu == "v4" else VERDICT]


def chay(viec):
    kieu, lan, j, phan = viec
    run, ra = Run(f"m5-judge-{kieu}-l{lan}-p{j}"), []
    for b in phan:
        m, tok, usd = goi(run, *request(kieu, b))
        v = args_tool(m, "verdict") or {}
        ra.append(dict(kieu=kieu, lan=lan, ma=b["ma"], run=b["run"], sai=b["sai"], nhan=v.get("correct", v.get("sufficient")),
                       ly_do=v.get("reason"), chep=v.get("deciding_words"), token=tok, usd=usd))
    return ra


def da_tieu():
    return sum(r["usd"] for g in ("*-m5-*-H-tong.json", "*-m5-judge-*.json") for f in RUNS_DIR.glob(g) for r in json.loads(f.read_text(encoding="utf-8")))


def bang(ten, rs):
    s, d = [r for r in rs if r["sai"]], [r for r in rs if not r["sai"]]
    print(f"{ten:<12}bắt {sum(r['nhan'] is False for r in s)}/{len(s)}   oan {sum(r['nhan'] is False for r in d)}/{len(d)}   không chấm {sum(r['nhan'] is None for r in rs)}")


if __name__ == "__main__":
    lo = sys.argv[1]
    ds = bai(lo)
    if "--thu" in sys.argv:
        print("\n---\n".join(m["content"] for m in request(sys.argv[2], ds[0])[0]), f"\n{len(ds)} bài, {sum(b['sai'] for b in ds)} sai")
        sys.exit()
    n = int(sys.argv[sys.argv.index("--lan") + 1]) if "--lan" in sys.argv else 1
    if lo == "H":
        if CUOI is None or list(RUNS_DIR.glob("*-m5-judge-H.json")):
            raise SystemExit("chưa khoá rubric, hoặc lô H đã được chấm: không chấm lại")
        kieu, n = ["cu", CUOI], 1
    else:
        kieu = sys.argv[2].split(",")
    if da_tieu() + 0.0006 * len(ds) * n * len(kieu) > TRAN_USD:
        raise SystemExit("có thể vượt trần")
    viec = [(k, i + 1, j, ds[j::4]) for k in kieu for i in range(n) for j in range(4)]
    with ThreadPoolExecutor(8) as ex:
        fs = [ex.submit(chay, v) for v in viec]
        try:
            kq = sum((f.result() for f in fs), [])
        except BaseException:
            ex.shutdown(cancel_futures=True)
            raise
    (RUNS_DIR / f"{datetime.now():%Y%m%d-%H%M%S}-m5-judge-{lo if lo == "H" else lo + "-" + "-".join(kieu)}.json").write_text(json.dumps(kq, ensure_ascii=False, indent=1), encoding="utf-8")
    for k in kieu:
        for i in range(n):
            bang(f"{k} lần {i + 1}", [r for r in kq if r["kieu"] == k and r["lan"] == i + 1])
        if n > 1:
            theo = {}
            for r in kq:
                if r["kieu"] == k:
                    theo.setdefault(r["run"], set()).add(r["nhan"])
            print(f"   đổi ý: {sum(len(v) > 1 for v in theo.values())}/{len(theo)}")
        if lo == "sua":  # chỉ in chi tiết của lô sửa, không để lộ lô H
            loi_ca = {}
            for r in kq:
                if r["kieu"] == k and (r["nhan"] is False) != r["sai"]:
                    loi_ca.setdefault(("lọt " if r["sai"] else "oan ") + r["ma"], []).append(f"[{r['chep']}] {r['ly_do']}" if r["chep"] else r["ly_do"])
            for c, ls in sorted(loi_ca.items()):
                print(f"   {c} x{len(ls)}: {ls[0]}")
    print(f"${sum(r['usd'] for r in kq):.3f}, cộng dồn ${da_tieu():.3f}")
