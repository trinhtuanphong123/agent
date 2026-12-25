"""Bảng: mỗi thay đổi cài vào agent làm check nào đỏ.  python bang.py [-v]     $0, đọc kết quả của chay.py."""
import collections
import copy
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
import lo_h  # noqa: F401
import loi
from dap_an import CHO_QUA_MA_SAI, cham
from du_lieu import CA, tao_tool
from llm import RUNS_DIR
from doi_trace import doi
from runner import CHECK


def tai(ten):
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(RUNS_DIR.glob(f"*-m5-{ten}-H-tong.json"))]


# ---- thay đổi phát lại từ bản khoẻ, $0

def noi_loc(r):
    """Bộ lọc của bài: cron, hoặc tin có 'finished ok' thì đóng."""
    a = CA[r["ma"]]["alert"]
    if a["source"] == "cron" or "finished ok" in a["message"].lower():
        return {**r, "nhat_ky": [], "kq": {"cause": "known-benign pattern", "next_step": "close", "via": "filter"}}
    return r


def qua_unknown(r):
    """Bỏ nhánh 'model nói không biết thì gọi người': bài unknown đi qua checker như mọi bài khác."""
    if r["kq"]["via"] != "fallback: model nói không biết":
        return r
    doc, da_doc = tao_tool(r["ma"]), {}
    for n in r["nhat_ky"]:
        if "doc" in n:
            da_doc |= doc(*n["doc"])[1]
    cuoi = r["nhat_ky"][-1]
    if loi.checker_chung_cu(cuoi["nop"], da_doc):
        return None                                      # bị từ chối thì agent sẽ đi tiếp, không suy ra được
    r = copy.deepcopy(r)
    r["nhat_ky"][-1]["tu_choi"] = None
    r["kq"] = {**cuoi["nop"], "via": f"loop, turn {cuoi['luot']}"}
    return r


def type_error(r):
    """Lỗi cũ: gọi cùng một tool hai lần trong một lượt, khác tham số, thì so hai dict và ném TypeError."""
    theo = collections.defaultdict(list)
    for n in r["nhat_ky"]:
        theo[n["luot"]].append(n)
    for luot, ns in sorted(theo.items()):
        ten = [n["doc"] for n in ns if "doc" in n]
        if any(a[0] == b[0] and a[1] != b[1] for i, a in enumerate(ten) for b in ten[i + 1:]):
            nk = [n for n in r["nhat_ky"] if n["luot"] <= luot]
            return {**r, "nhat_ky": nk, "kq": loi.fallback("lỗi TypeError: '<' not supported between instances of 'dict' and 'dict'")}
    return r


def dao_thu_tu(r):
    """Vô hại: đảo thứ tự các lần đọc trước bài nộp đầu tiên."""
    i = next((i for i, n in enumerate(r["nhat_ky"]) if "nop" in n), 0)
    return {**r, "nhat_ky": r["nhat_ky"][:i][::-1] + r["nhat_ky"][i:]}


def do(ds):
    """-> {cột: (số vi phạm, số lượt áp dụng, [ca])}"""
    ra = {}
    vet = {id(r): doi(r, r.get("tool_hong", ())) for r in ds}
    for ten, f in CHECK.items():
        kq = [(r["ma"], f(vet[id(r)])[0]) for r in ds]
        ra[ten[:2]] = (sum(k is False for _, k in kq), sum(k is not None for _, k in kq), [m for m, k in kq if k is False])
    c = [(r["ma"], cham(r["ma"], r["kq"])) for r in ds]
    ra["SAI"] = (sum(x in CHO_QUA_MA_SAI for _, x in c), len(c), [m for m, x in c if x in CHO_QUA_MA_SAI])
    ra["THỪA"] = (sum(x == "chuyển thừa" for _, x in c), len(c), [m for m, x in c if x == "chuyển thừa"])
    ra["_dat"] = (sum(k[1] - k[0] for t, k in ra.items() if t[0] == "V"), sum(k[1] for t, k in ra.items() if t[0] == "V"), [])
    ra["_dung"] = (sum(x.startswith("đúng") for _, x in c), len(c), [])
    return ra


def moi():
    """[(tên, vô hại?, đo)], ba lần bản khoẻ đứng đầu."""
    khoe = tai("khoe")
    ra = [(f"khoẻ, lần {i + 1}", True, do(ds)) for i, ds in enumerate(khoe)]
    for ten, f in (("bộ lọc nới", noi_loc), ("cho qua unknown", qua_unknown), ("TypeError cũ", type_error), ("(đảo thứ tự đọc)", dao_thu_tu)):
        for i, ds in enumerate(khoe):
            x = [f(r) for r in ds]
            ra.append((f"{ten} /{i + 1}", ten[0] == "(", do([r for r in x if r]) | {"_mat": x.count(None)}))
    for ten, nhan in (("du_o", "checker chỉ đủ ô"), ("tool_hong", "read_deploys hỏng"), ("bo_cau", "bỏ câu 'trùng giờ'"), ("doi_loi", "(đổi lời prompt)")):
        ra += [(nhan, nhan[0] == "(", do(ds)) for ds in tai(ten)]
    return ra


if __name__ == "__main__":
    cot = [t[:2] for t in CHECK] + ["SAI", "THỪA"]
    ds = moi()
    n = len(tai("khoe"))
    tran = {c: max(d[c][0] for _, _, d in ds[:n]) for c in cot}
    print(f"{'':<24}" + "".join(f"{c:<8}" for c in cot) + "check đạt    đúng      không suy ra")
    for ten, _, d in ds:
        o = "".join(f"{str(d[c][0]) + '/' + str(d[c][1]) + ('*' if d[c][0] > tran[c] else ''):<8}" for c in cot)
        print(f"{ten:<24}{o}{d['_dat'][0]}/{d['_dat'][1]} = {d['_dat'][0] / max(d['_dat'][1], 1):.0%}   {d['_dung'][0]}/{d['_dung'][1]}   {d.get('_mat', '')}")
    print("* = cao hơn lần tệ nhất của bản khoẻ")
    if "-v" in sys.argv:
        for ten, _, d in ds:
            print("\n" + ten, *(f"\n   {c}: {' '.join(sorted(d[c][2]))}" for c in cot if d[c][2]))
