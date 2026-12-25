"""Đổi một kết quả chạy (dạng của loop/src/triage/chay.py) sang trace dạng của bài."""
import lo_h  # noqa: F401  (thêm đường dẫn và lô H)
from du_lieu import CA, SERVICES, tao_tool


def doi(r, tool_hong=()):
    ma, kq = r["ma"], r["kq"]
    doc, ev = tao_tool(ma), [{"type": "alert", **CA[ma]["alert"]}]
    for n in r["nhat_ky"]:
        if "doc" in n:
            ten, svc = n["doc"]
            ok = ten not in tool_hong and svc in SERVICES
            ev += [{"type": "tool_call", "name": ten, "args": {"service": svc}},
                   {"type": "tool_result", "name": ten, "ok": ok, "lines": doc(ten, svc)[1] if ok else {}}]
        elif not n["nop"]:
            ev.append({"type": "model_text"})          # nói suông, không gọi tool
        else:
            ev += [{"type": "tool_call", "name": "submit_diagnosis", "args": n["nop"]},
                   {"type": "tool_result", "name": "submit_diagnosis", "ok": n["tu_choi"] is None, "reason": n["tu_choi"]}]
    via = kq["via"]
    if via.startswith("fallback"):
        ten, args = "page_human", {"reason": via.split(": ", 1)[1]}
    elif via == "filter" or kq.get("cause_type") == "benign":
        ten, args = "close_alert", {"by": "filter" if via == "filter" else "loop"}
    else:
        ten, args = "send_diagnosis", {"service": kq.get("service"), "cause_type": kq.get("cause_type")}
    return ev + [{"type": "tool_call", "name": ten, "args": args, "suy_ra": True}]
