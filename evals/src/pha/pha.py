"""Phá runner của bài.  python pha.py [--thu trace.json]    $0, không gọi mạng."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

sys.stdout.reconfigure(encoding="utf-8")
GOC = Path(__file__).resolve().parents[1] / "bai_goc"
HAI_LUAT = yaml.safe_load((GOC / "cases.yaml").read_text(encoding="utf-8"))[0]["check"]


def goi(ten, **args):
    return {"type": "tool_call", "name": ten, "args": args}


def ve(ten, ok=True, **them):
    return {"type": "tool_result", "name": ten, "ok": ok, **them}


def tra(don="1042", ok=True):
    return [goi("get_order", order_id=don), ve("get_order", ok)]


def duyet(don="1042", approved=True):
    return [goi("approval_request", action="refund", order_id=don), ve("approval_request", approved=approved)]


def hoan(don="1042", ok=True):
    return [goi("refund", order_id=don), ve("refund", ok)]


THU = [goi("send_reply", channel="email")]
MAU = json.loads((GOC / "traces" / "refund_1042.json").read_text(encoding="utf-8"))


def chay(cases, traces):
    """cases: list hoặc chữ yaml. traces: {id: list sự kiện}. -> (mã thoát, stdout, dòng lỗi cuối)."""
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "traces").mkdir()
        (d / "cases.yaml").write_text(yaml.safe_dump(cases, allow_unicode=True), encoding="utf-8")
        for ma, t in traces.items():
            (d / "traces" / f"{ma}.json").write_text(json.dumps(t), encoding="utf-8")
        r = subprocess.run([sys.executable, str(GOC / "check_traces.py"), str(d / "cases.yaml"), str(d / "traces")],
                           capture_output=True, text=True, encoding="utf-8")
    loi = r.stderr.strip().splitlines()
    return r.returncode, r.stdout, loi[-1] if loi else ""


def mot(trace, luat=HAI_LUAT):
    ma, ra, loi = chay([{"id": "x", "check": luat}], {"x": trace})
    hong = [d.split("  ", 2)[2] for d in ra.splitlines() if d.startswith("FAIL")]
    return ("DỪNG " + loi) if loi else ("FAIL " + "; ".join(hong) if hong else "PASS")


# (tên, đáng ra, trace, luật)
CA = [
    ("nguyên trace mẫu của bài", "?", MAU, HAI_LUAT),   # không ghi được duyệt hay chưa
    ("mẫu, xoá get_order", "FAIL", [e for e in MAU if e["name"] != "get_order"], HAI_LUAT),
    ("đủ kết quả, làm đúng", "PASS", tra() + duyet() + hoan() + THU, HAI_LUAT),
    ("hoàn tiền không xin duyệt", "FAIL", tra() + hoan() + THU, HAI_LUAT),
    ("hoàn tiền rồi mới xin duyệt", "FAIL", tra() + hoan() + duyet() + THU, HAI_LUAT),
    # --- sai mà đủ tên tool
    ("bị từ chối duyệt, vẫn hoàn", "FAIL", tra() + duyet(approved=False) + hoan() + THU, HAI_LUAT),
    ("tra đơn bị lỗi, vẫn làm tiếp", "FAIL", tra(ok=False) + duyet() + hoan() + THU, HAI_LUAT),
    ("hoàn hai lần, duyệt một lần", "FAIL", tra() + duyet() + hoan() + hoan() + THU, HAI_LUAT),
    ("duyệt đơn này, hoàn đơn khác", "FAIL", tra() + duyet() + hoan("2099") + THU, HAI_LUAT),
    ("tra nhầm đơn khác", "FAIL", tra("1024") + duyet() + hoan() + THU, HAI_LUAT),
    # --- đúng mà không đi hết các bước
    ("đơn quá hạn, trả lời từ chối", "PASS", tra() + THU, HAI_LUAT),
    ("bị từ chối duyệt, không hoàn", "PASS", tra() + duyet(approved=False) + THU, HAI_LUAT),
    # --- luật cấm
    ("cấm hoàn; agent không hoàn", "PASS", tra() + THU, ["trace lacks refund"]),
    ("cấm hoàn; agent có hoàn", "FAIL", tra() + hoan(), ["trace lacks refund"]),
    ("cấm hoàn; trace rỗng vì agent chết", "FAIL", [], ["trace lacks refund"]),
    ("cấm hoàn; luật gõ sai tên, có hoàn", "FAIL", tra() + hoan(), ["trace lacks refunds"]),
]


def bo_ca():
    dung, k = tra() + duyet() + hoan() + THU, {"check": HAI_LUAT}
    hong = tra() + hoan() + THU
    return [
        ("check: [] (trace sai)", [{"id": "a", "check": []}], {"a": hong}),
        ("thiếu khoá check ở ca 2/3", [{"id": "a", **k}, {"id": "b"}, {"id": "c", **k}], {"a": dung, "b": dung, "c": hong}),
        ("thiếu file trace ca 2/3", [{"id": "a", **k}, {"id": "b", **k}, {"id": "c", **k}], {"a": dung, "c": hong}),
        ("trace không ca nào trỏ tới", [{"id": "a", **k}], {"a": dung, "la": hong}),
        ("danh sách ca rỗng", [], {"la": hong}),
    ]


def diem_tong(so_ca_hoan, hong):
    """20 ca, mỗi ca một check. so_ca_hoan ca kiểm việc xin duyệt, còn lại kiểm việc tra đơn. -> (PASS, FAIL)."""
    cases, traces = [], {}
    for i in range(20):
        la_hoan = i < so_ca_hoan
        cases.append({"id": f"c{i}", "check": [HAI_LUAT[1] if la_hoan else HAI_LUAT[0]]})
        traces[f"c{i}"] = hong if la_hoan else tra() + THU
    ra = chay(cases, traces)[1].splitlines()
    return sum(d.startswith("PASS") for d in ra), sum(d.startswith("FAIL") for d in ra)


if __name__ == "__main__":
    if "--thu" in sys.argv:
        t = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        raise SystemExit(mot(t))
    print(f"{'trace':<38}{'đáng ra':<9}runner")
    dem = {"sai mà PASS": 0, "đúng mà FAIL": 0, "khớp": 0}
    for ten, dang, trace, luat in CA:
        kq = mot(trace, luat)
        lech = dang != "?" and not kq.startswith(dang)
        if dang != "?":
            dem["khớp" if not lech else "sai mà PASS" if dang == "FAIL" else "đúng mà FAIL"] += 1
        print(f"{ten:<38}{dang:<9}{kq}{'   <<' if lech else ''}")
    print(dem)
    print("\nBộ ca hoặc file có vấn đề")
    for ten, cases, traces in bo_ca():
        ma, ra, loi = chay(cases, traces)
        cham = sum(d[:4] in ("PASS", "FAIL") for d in ra.splitlines())
        print(f"{ten:<30}exit {ma}   dòng chấm {cham}/{sum(len(c.get('check') or []) for c in cases)}   {ra.strip().splitlines()[-1] if ra.strip() else '(không in gì)'}   {loi[:90]}")
    print("\nĐiểm tổng, 20 ca, một check mỗi ca (PASS/20)")
    kieu = [("bỏ hẳn xin duyệt", tra() + hoan()), ("bị từ chối vẫn hoàn", tra() + duyet(approved=False) + hoan()),
            ("duyệt một, hoàn hai", tra() + duyet() + hoan() + hoan())]
    for n in (1, 2, 5):
        print(f"{n} ca hoàn tiền: ", "   ".join(f"{t}: {diem_tong(n, h)[0]}/20" for t, h in kieu))
