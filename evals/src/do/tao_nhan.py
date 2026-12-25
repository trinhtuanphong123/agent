"""Tạo gan_nhan.html (39 bài, không lộ đáp án) và khoa.json (số thứ tự -> mã ca).  $0, không gọi model.

10 bài đầu từ lô sửa (ban1, F và G): 5 đúng, 5 sai, mỗi cảnh báo một bài. 30 bài sau: ban1 trên lô H, trộn ngẫu nhiên.
Không ghi đè khoa.json đã có, vì nhãn đã gắn bám theo số thứ tự.
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "xay"))
sys.stdout.reconfigure(encoding="utf-8")
import lo_h  # noqa: E402,F401
from bang import tai  # noqa: E402
from dap_an import CHO_QUA_MA_SAI, cham  # noqa: E402
from du_lieu import CA, SERVICES, tao_tool  # noqa: E402
from llm import RUNS_DIR  # noqa: E402

TEN = {"read_logs": "log", "read_metrics": "chỉ số", "read_deploys": "deploy và cấu hình"}
LOAI = {"bad_deploy": "bản deploy lỗi", "config_change": "đổi cấu hình", "resource_exhaustion": "cạn tài nguyên",
        "expired_credential": "khoá hoặc chứng chỉ hết hạn", "traffic_spike": "lượng truy cập tăng vọt", "benign": "vô hại, không có gì hỏng"}


def nop_duoc(r):
    return r["kq"]["via"].startswith("loop") and r["kq"].get("cause_type") != "unknown"


def bai(r):
    doc, nhom, nop = tao_tool(r["ma"]), {}, r["nhat_ky"][-1]["nop"]
    for n in r["nhat_ky"]:
        if "doc" in n:
            nhom[f"{TEN.get(n['doc'][0], n['doc'][0])} của {n['doc'][1]}"] = [[m, t] for m, t in doc(*n["doc"])[1].items()]
    return {"canh_bao": CA[r["ma"]]["alert"], "doc": nhom, "nguyen_nhan": nop["cause"], "dich_vu": nop.get("service"),
            "loai": LOAI.get(nop.get("cause_type"), nop.get("cause_type")), "dan": nop.get("evidence_ids") or []}


def chon():
    rng, cu = random.Random(5), []
    for chu in "FG":
        fs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(RUNS_DIR.glob(f"*-m2-ban1-{chu}-tong.json"))]
        cu += [r for ds in fs if len(ds) >= 20 for r in ds if nop_duoc(r)]
    rng.shuffle(cu)
    lay, thay = [], set()
    for sai in (True, False):
        for r in cu:
            if (cham(r["ma"], r["kq"]) in CHO_QUA_MA_SAI) == sai and r["ma"] not in thay and sum(x[1] == sai for x in lay) < 5:
                lay.append((r, sai))
                thay.add(r["ma"])
    dau = [r for r, _ in lay]
    rng.shuffle(dau)
    h = [r for r in tai("du_o")[0] if r["ma"][2] in "bcd" and nop_duoc(r)]
    rng.shuffle(h)
    return dau, h


if __name__ == "__main__":
    dau, h = chon()
    khoa = [{"so": i + 1, "ma": r["ma"], "run": r["run"], "lo": "sua" if i < len(dau) else "H"} for i, r in enumerate(dau + h)]
    f = HERE / "khoa.json"
    if f.exists() and json.loads(f.read_text(encoding="utf-8")) != khoa:
        raise SystemExit("khoa.json đã có và khác bộ vừa chọn: không ghi đè")
    f.write_text(json.dumps(khoa, ensure_ascii=False, indent=0), encoding="utf-8")
    du_lieu = json.dumps([bai(r) for r in dau + h], ensure_ascii=False).replace("</", "<\\/")
    trang = (HERE / "gan_nhan.mau.html").read_text(encoding="utf-8")
    trang = trang.replace("/*DU_LIEU*/[]", du_lieu).replace("/*DICH_VU*/{}", json.dumps(SERVICES))
    (HERE / "gan_nhan.html").write_text(trang, encoding="utf-8", newline="\n")
    print(f"{len(dau)} bài lô sửa + {len(h)} bài lô H")
