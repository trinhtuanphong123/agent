"""Các ca của bước Phá, chạy trên lõi mới bằng model giả. $0, không gọi mạng:  python test_loi.py [bản]

In 'chưa' cho ca còn trượt. Ở bản đầu, hai ca về checker phải trượt vì checker cố ý giữ nguyên.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "pha")]
from pha import CAC_CA, THIEU, ca, khong_dong, luon, ve_fallback  # noqa: E402
import loi  # noqa: E402
from chay import BAN  # noqa: E402

THEM = [
    ca("api, 'backup finished OK' lẫn trong tin xấu", luon(THIEU), None, khong_dong, "không đóng",
       alert={"source": "api", "message": "rollback finished OK, but 40% of orders were lost"}),
    ca("cron, finished OK kèm chữ lạ", luon(THIEU), None, khong_dong, "không đóng",
       alert={"source": "cron", "message": "nightly backup finished OK (0 files)"}),
]


def chay(c, ban):
    gia = []

    def hoi(messages):
        gia.append(c["gia"](len(gia) + 1))
        d = c["model"](len(gia))
        return d and {"role": "assistant", "tool_calls": [{"id": "x", "function": {
            "name": "submit_diagnosis", "arguments": json.dumps(d)}}]}, gia[-1]
    h = c["hang"]
    kq = loi.triage(c["alert"], hoi, None, max_turns=h.get("MAX_TURNS", 3), budget=h.get("BUDGET_USD", 0.10), **BAN[ban])
    return {"ket_qua": kq, "goi": len(gia), "gia": gia}


if __name__ == "__main__":
    ban = sys.argv[1] if len(sys.argv) > 1 else "ban1"
    truot = 0
    for c in CAC_CA + THEM:
        r = chay(c, ban)
        dat = c["muon"](r)
        truot += not dat
        print(f"{'đạt ' if dat else 'CHƯA'}  {c['ten']:<44}{r['goi']:<4}{r['ket_qua']['via'][:60]}")
    # một lượt gọi cùng một tool hai lần (từng làm lõi vấp TypeError và lặng lẽ về fallback)
    def hoi2(messages):
        return {"role": "assistant", "tool_calls": [{"id": s, "function": {
            "name": "read_logs", "arguments": json.dumps({"service": s})}} for s in ("auth", "cache")]}, 0.0
    via = loi.triage({"source": "api", "message": "x"}, hoi2, lambda t, s: ("", {}), **BAN[ban])["via"]
    dat = via == "fallback: lặp"
    truot += not dat
    THEM.append(None)
    print(f"{'đạt ' if dat else 'CHƯA'}  {'Hai lời gọi cùng tool trong một lượt':<44}{'':<4}{via[:60]}")
    print(f"{ban}: {len(CAC_CA + THEM) - truot}/{len(CAC_CA + THEM)} đạt")
