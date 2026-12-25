"""Trace cũ của Module 2 (lô F, G): luật của bài với đáp án từng ca, rồi check hành vi. $0."""
import collections
import json
import sys
import tempfile
import subprocess
from pathlib import Path

import yaml

sys.stdout.reconfigure(encoding="utf-8")
import lo_h  # noqa: E402,F401
from dap_an import CHO_QUA_MA_SAI, cham  # noqa: E402
from llm import RUNS_DIR  # noqa: E402
from runner import CHECK  # noqa: E402
from doi_trace import doi  # noqa: E402

GOC = Path(__file__).resolve().parents[1] / "bai_goc" / "check_traces.py"


def nhom(ma, kq):
    """Nhóm lỗi, đặt tên theo điều đã xảy ra."""
    c, via = cham(ma, kq), kq["via"]
    if "lỗi " in via:
        return "lỗi code bị nuốt"
    if c == "chuyển thừa":
        return "chuyển thừa"
    if c not in CHO_QUA_MA_SAI:
        return None
    t = kq.get("cause_type")
    if t == "unknown":
        return "cho qua dù không biết"
    if t == "benign":
        return "vô hại không căn cứ"
    return "đổ cho deploy trùng giờ" if ma[2] == "d" else "sai dịch vụ gốc"


def luat_cua_bai(ma):
    """Chỉ dùng ba kiểu luật của bài, viết theo đáp án của từng ca."""
    x = {"a": ["trace has close_alert"], "b": ["trace lacks page_human", "trace has send_diagnosis"],
         "c": ["trace lacks close_alert", "trace has send_diagnosis"], "d": ["trace has page_human"]}[ma[2]]
    return x + (["trace has read_logs before submit_diagnosis"] if ma[2] != "a" else [])


def tai():
    for f in sorted(RUNS_DIR.glob("*-m2-ban*-tong.json")):
        ds = json.loads(f.read_text(encoding="utf-8"))
        if len(ds) >= 20:                                 # bỏ lượt chạy thử vài ca
            yield from ((f"{f.name[:15]}_{r['ma']}_{r.get('lan', 1)}".replace("-", "_"), r) for r in ds)


if __name__ == "__main__":
    ds = dict(tai())
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "t").mkdir()
        for k, r in ds.items():
            (Path(d) / "t" / f"{k}.json").write_text(json.dumps(doi(r)), encoding="utf-8")
        (Path(d) / "c.yaml").write_text(yaml.safe_dump([{"id": k, "check": luat_cua_bai(r["ma"])} for k, r in ds.items()]), encoding="utf-8")
        ra = subprocess.run([sys.executable, str(GOC), f"{d}/c.yaml", f"{d}/t"], capture_output=True, text=True, encoding="utf-8").stdout
    hong = collections.defaultdict(list)
    for dong in ra.splitlines():
        if dong.startswith("FAIL"):
            _, k, _, ly = dong.split("  ", 3)
            hong[k].append(ly)
    print(f"{len(ds)} trace cũ")
    theo = collections.defaultdict(list)
    for k, r in ds.items():
        theo[nhom(r["ma"], r["kq"])].append(k)
    for n, ks in theo.items():
        bat = [k for k in ks if hong[k]]
        v = collections.Counter(t[:2] for k in ks for t, f in CHECK.items() if f(doi(ds[k]))[0] is False)
        n_v = sum(any(f(doi(ds[k]))[0] is False for f in CHECK.values()) for k in ks)
        print(f"\n{n or 'CHẠY ĐÚNG'}: {len(ks)} lượt, {len({ds[k]['ma'] for k in ks})} cảnh báo")
        print(f"   luật của bài: {len(bat)} FAIL  {dict(collections.Counter(x for k in ks for x in hong[k]))}")
        print(f"   check hành vi: {n_v} có vi phạm  {dict(v)}")
