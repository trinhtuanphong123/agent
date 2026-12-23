"""Lõi: bộ lọc, loop có phanh, fallback. Không biết gì về nhà cung cấp model hay đáp án.

So với khung của bài (pha/hybrid.py), bảy lỗ hổng tìm ra ở bước Phá đã vá; checker thì giữ nguyên ở bản đầu.
"""
import json
import re

from du_lieu import SERVICES

MAX_TURNS = 12       # một lượt = một lần gọi model, gồm cả lượt đi đọc bằng chứng (chạy thử: 6 là quá ít)
BUDGET_USD = 0.01    # mỗi cảnh báo, theo giá thật tính từ token

CAUSE_TYPES = ["bad_deploy", "config_change", "resource_exhaustion", "expired_credential", "traffic_spike", "benign", "unknown"]

SYSTEM = """You triage one production alert. Find the root cause and propose the next step.

Services:
{svc}

Read evidence with the tools, then call submit_diagnosis. Every evidence line has an id in square brackets.
- service and cause_type name where the problem started and what happened there, not where the symptom shows.
- A cause is established only if evidence links it to the symptom. Happening at about the same time is not enough.
- If the evidence does not establish a cause, use cause_type unknown. If nothing is wrong, use benign.
""".format(svc="\n".join(f"- {k}: {v}" for k, v in SERVICES.items()))


def _tool(ten, mo_ta, props):
    return {"type": "function", "function": {"name": ten, "description": mo_ta, "parameters": {
        "type": "object", "properties": props, "required": list(props)}}}


_SVC = {"service": {"type": "string", "enum": list(SERVICES)}}
TOOLS = [
    _tool("read_logs", "Recent log lines of one service.", _SVC),
    _tool("read_metrics", "Recent metrics of one service.", _SVC),
    _tool("read_deploys", "Recent deploys and config changes of one service.", _SVC),
    _tool("submit_diagnosis", "Submit the final diagnosis.", {
        "cause": {"type": "string", "description": "Root cause, one sentence."},
        "next_step": {"type": "string", "description": "One concrete next step."},
        **_SVC, "cause_type": {"type": "string", "enum": CAUSE_TYPES},
        "evidence_ids": {"type": "array", "items": {"type": "string"}, "description": "Ids of the lines that support the cause."}}),
]

# Chỉ đóng khi cả nguồn lẫn TOÀN BỘ nội dung khớp một mẫu đã biết là tốt. Thừa một chữ cũng đưa vào loop.
MAU_VO_HAI = re.compile(r"(?:nightly|weekly) (?:backup|report|vacuum) finished ok|(?:log rotation|certificate check) finished ok")


def bo_loc(alert):
    if alert["source"] == "cron" and MAU_VO_HAI.fullmatch(alert["message"].strip().lower()):
        return {"cause": "known-benign pattern", "next_step": "close", "via": "filter"}
    return None


# ---- checker: trả về None nếu cho qua, hoặc lý do từ chối

def checker_du_o(d, da_doc):
    """Nguyên của bài: có nguyên nhân và bước tiếp theo."""
    return None if d.get("cause") and d.get("next_step") else "cause and next_step must both be filled in"


def checker_ma_that(d, da_doc):
    """Sửa 1: phải dẫn mã bằng chứng, và mã đó phải là dòng model đã đọc trong lần chạy này."""
    ma = d.get("evidence_ids") or []
    la = [m for m in ma if m not in da_doc]
    return checker_du_o(d, da_doc) or (None if ma and not la else f"evidence_ids must be ids you have read; not found: {la}")


BO_QUA = set("from with instead yesterday config days repeated requests version service".split()) | {
    w for s in SERVICES for w in s.split("-")}


def _tu(dong):
    """Từ riêng trong một dòng bằng chứng: tên lớp, tham số, đường dẫn, số phiên bản."""
    dong = dong.lower()
    return set(re.findall(r"v\d+\.\d+", dong)) | {w for w in re.findall(r"[a-z_][a-z0-9_]{3,}", dong)} - BO_QUA


def checker_chung_cu(d, da_doc):
    """Sửa 2: mỗi loại kết luận phải kèm loại chứng cứ của nó.
    Đổ cho một thay đổi: dòng thay đổi và dòng triệu chứng được dẫn phải nhắc chung một từ riêng.
    Vô hại: phải dẫn một dòng có runbook. Còn lại: phải dẫn ít nhất một dòng log hay metric."""
    if sai := checker_ma_that(d, da_doc):
        return sai
    dan = {m: da_doc[m] for m in d["evidence_ids"]}
    thay_doi = [t for m, t in dan.items() if m[0] == "D"]
    trieu_chung = [t for m, t in dan.items() if m[0] != "D"]
    loai = d.get("cause_type")
    if loai in ("bad_deploy", "config_change"):
        if not any(_tu(a) & _tu(b) for a in thay_doi for b in trieu_chung):
            return "blaming a change needs a cited deploy line and a cited log or metric line that refer to the same specific thing"
    elif loai == "benign":
        if not any("runbook" in t for t in dan.values()):
            return "benign needs a cited line showing this is documented, expected behaviour"
    elif not trieu_chung:
        return "cite at least one log or metric line"
    return None


def fallback(ly_do):
    return {"cause": "unresolved by agent", "next_step": "page on-call with raw alert", "via": f"fallback: {ly_do}"}


def triage(alert, hoi, doc, checker=checker_du_o, noi_ly_do=False, max_turns=MAX_TURNS, budget=BUDGET_USD, nhat_ky=None):
    """hoi(messages) -> (message của model, tiền thật của lượt). doc(tool, service) -> (chữ, {mã: dòng})."""
    try:
        return bo_loc(alert) or _loop(alert, hoi, doc, checker, noi_ly_do, max_turns, budget,
                                      nhat_ky if nhat_ky is not None else [])
    except Exception as e:                       # mọi lỗi cũng là một lối ra
        return fallback(f"lỗi {type(e).__name__}: {str(e)[:200]}")


def _loop(alert, hoi, doc, checker, noi_ly_do, max_turns, budget, nhat_ky):
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": "Alert: " + json.dumps(alert)}]
    da_thay, da_doc, tieu = set(), {}, 0.0
    for luot in range(1, max_turns + 1):
        msg, usd = hoi(messages)
        tieu += usd
        messages.append({k: v for k, v in msg.items() if v is not None})
        goi = [(c["id"], c["function"]["name"], json.loads(c["function"]["arguments"] or "{}")) for c in msg.get("tool_calls") or []]
        tra_loi = []
        for id_, ten, args in goi or [(None, "submit_diagnosis", {})]:   # chỉ nói suông = nộp giấy trắng
            if ten == "submit_diagnosis":
                if checker is checker_chung_cu and args.get("cause_type") == "unknown":
                    nhat_ky.append({"luot": luot, "nop": args, "tu_choi": "unknown"})
                    return fallback("model nói không biết")
                ly_do = checker(args, da_doc)
                nhat_ky.append({"luot": luot, "nop": args, "tu_choi": ly_do})
                if ly_do is None:
                    return {**args, "via": f"loop, turn {luot}"}
                chu = "Not accepted" + (f": {ly_do}" if noi_ly_do else ".")
            else:
                chu, ma = doc(ten, args.get("service"))
                da_doc |= ma
                nhat_ky.append({"luot": luot, "doc": [ten, args.get("service")]})
            tra_loi.append({"role": "tool", "tool_call_id": id_, "name": ten, "content": chu} if id_ else
                           {"role": "user", "content": chu + " Use the submit_diagnosis tool."})
        dau_vet = json.dumps(sorted(json.dumps([t, a], sort_keys=True) for _, t, a in goi) if goi else msg.get("content"))
        if dau_vet in da_thay:
            return fallback("lặp")               # giống bất kỳ lượt nào trước đó, không chỉ lượt liền trước
        da_thay.add(dau_vet)
        if tieu > budget:
            return fallback("hết tiền")
        messages += tra_loi
    return fallback("hết lượt")
