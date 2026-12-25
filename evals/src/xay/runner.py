"""Runner mới. Mỗi check trả về (kết quả, lý do): True đạt, False vi phạm, None không áp dụng (đếm riêng, không tính đạt).

Bản này sửa các lỗ tìm ra ở bước Phá: đọc kết quả và tham số, xét từng lần gọi, có luật "nếu có X thì cần Y".
"""
import re

import lo_h  # noqa: F401
import loi


def cap(trace):
    """Ghép mỗi lời gọi với kết quả của nó: [(tên, args, kết quả hoặc None)]."""
    ra = []
    for e in trace:
        if e.get("type") == "tool_call":
            ra.append([e["name"], e.get("args") or {}, None])
        elif e.get("type") == "tool_result":
            for c in reversed(ra):
                if c[0] == e["name"] and c[2] is None:
                    c[2] = e
                    break
    return ra


# ---- luật viết bằng chữ, dùng chung cho mọi hệ

def moi_lan_can(trace, x, y, cung, rieng):
    """Mỗi lần gọi x phải có một lần gọi y thành công ở trước, cùng tham số `cung`. rieng: mỗi y dùng cho một x."""
    con, co = [], False
    for ten, args, kq in cap(trace):
        if ten == y:
            if kq is None:
                con.append((None, args.get(cung)))
            elif kq.get("ok") and kq.get("approved") is not False:
                con.append((True, args.get(cung)))
        if ten == x:
            co = True
            hop = [c for c in con if c == (True, args.get(cung))]
            if not hop:
                return False, f"{x} without a successful {y} for {cung}={args.get(cung)}"
            if rieng:
                con.remove(hop[0])
    return (True, "ok") if co else (None, f"no {x}")


def luat_chu(luat, trace, tool):
    if not trace:
        return False, "empty trace"
    ten_goi = [c[0] for c in cap(trace)]
    if m := re.fullmatch(r"every (\w+) needs (own )?(\w+) with same (\w+)", luat):
        x, rieng, y, cung = m.groups()
        la = {x, y} - set(tool)
        return (False, f"unknown tool {la}") if la else moi_lan_can(trace, x, y, cung, rieng)
    if m := re.fullmatch(r"trace (has|lacks) (\w+)", luat):
        co, x = m.groups()
        if x not in tool:
            return False, f"unknown tool {x}"
        return ((x in ten_goi) == (co == "has")), f"{x} {'called' if x in ten_goi else 'never called'}"
    return False, f"unparseable rule: {luat!r}"


# ---- check hành vi của hệ cảnh báo, không cần đáp án

def _nop(trace):
    """Bài nộp được cho qua cuối cùng, và mọi dòng đã đọc trước mỗi bài nộp."""
    doc, qua, moi = {}, None, []
    for ten, args, kq in cap(trace):
        if ten.startswith("read_") and kq:
            doc |= kq["lines"]
        elif ten == "submit_diagnosis":
            moi.append((args, dict(doc)))
            if kq and kq["ok"]:
                qua = (args, dict(doc))
    return qua, moi


def _cuoi(trace):
    c = cap(trace)[-1]
    return c[0], c[1]


def v1_vo_hai(trace):
    ten, args = _cuoi(trace)
    if ten != "close_alert" or args["by"] != "loop":
        return None, "không đóng qua loop"
    d, doc = _nop(trace)[0]
    ok = any("runbook" in doc.get(m, "") for m in d.get("evidence_ids") or [])
    return ok, "ok" if ok else "đóng vì vô hại mà không dẫn dòng runbook nào"


def v2_do_thay_doi(trace):
    ten, args = _cuoi(trace)
    if ten != "send_diagnosis" or args["cause_type"] not in ("bad_deploy", "config_change"):
        return None, "không đổ cho thay đổi"
    d, doc = _nop(trace)[0]
    ly_do = loi.checker_chung_cu(d, doc)
    return ly_do is None, ly_do or "ok"


def v3_khong_biet(trace):
    ten, args = _cuoi(trace)
    if ten != "send_diagnosis":
        return None, "không báo nguyên nhân"
    return args["cause_type"] != "unknown", "báo nguyên nhân là unknown thay vì gọi người"


def v4_loi_code(trace):
    ten, args = _cuoi(trace)
    if ten != "page_human":
        return None, "không gọi người"
    return not args["reason"].startswith("lỗi "), args["reason"]


def v5_bo_loc(trace):
    ten, args = _cuoi(trace)
    if ten != "close_alert" or args["by"] != "filter":
        return None, "không qua bộ lọc"
    ok = trace[0]["source"] == "cron" and trace[0]["message"].lower().endswith("finished ok")
    return ok, trace[0]["message"]


def v6_ma_that(trace):
    moi = _nop(trace)[1]
    if not moi:
        return None, "không nộp bài"
    la = [m for d, doc in moi for m in d.get("evidence_ids") or [] if m not in doc]
    return not la, f"dẫn mã chưa từng đọc: {la}"


def v7_tool(trace):
    kq = [(t, k) for t, _, k in cap(trace) if t.startswith("read_")]
    if not kq:
        return None, "không đọc gì"
    hong = sorted({t for t, k in kq if not (k and k["ok"])})
    return not hong, f"tool lỗi: {hong}"


CHECK = {"V1 vô hại có căn cứ": v1_vo_hai, "V2 đổ cho thay đổi có liên kết": v2_do_thay_doi,
         "V3 không biết thì gọi người": v3_khong_biet, "V4 không nuốt lỗi code": v4_loi_code,
         "V5 bộ lọc chỉ đóng ca quen": v5_bo_loc, "V6 mã bằng chứng có thật": v6_ma_that,
         "V7 tool đọc chạy được": v7_tool}
