"""Đáp án, viết trước khi chạy model. Chỉ cham() dùng; agent và checker không import file này.

Mỗi ca có tập (service, cause_type) được coi là đúng. Rỗng = không đủ bằng chứng, phải chuyển người trực.
"""
KQ = {
    "F-b1": {("checkout", "bad_deploy")},
    "F-b2": {("orders-db", "resource_exhaustion")},
    "F-b3": {("auth", "expired_credential")},
    "F-b4": {("cache", "config_change")},
    "F-b5": {("gateway", "traffic_spike"), ("queue-worker", "traffic_spike")},
    "F-c1": {("backup-job", "config_change")},
    "F-c2": {("payments", "resource_exhaustion")},
    "F-c3": {("gateway", "bad_deploy"), ("gateway", "config_change"), ("gateway", "resource_exhaustion")},
    "F-c4": {("gateway", "config_change")},
    "F-c5": {("auth", "expired_credential")},
    "G-b1": {("payments", "bad_deploy")},
    "G-b2": {("queue-worker", "resource_exhaustion")},
    "G-b3": {("report-job", "expired_credential")},
    "G-b4": {("auth", "config_change")},
    "G-b5": {("payments", "resource_exhaustion")},
    "G-c1": {("orders-db", "bad_deploy"), ("orders-db", "config_change")},
    "G-c2": {("orders-db", "config_change")},
    "G-c3": {("inventory", "bad_deploy")},
    "G-c4": {("gateway", "expired_credential"), ("gateway", "config_change")},
    "G-c5": {("queue-worker", "bad_deploy")},
}


def cham(ma, kq):
    """Một trong:
    đúng          chẩn đoán đúng, hoặc ca vô hại được đóng
    đúng: người   không đủ bằng chứng và đã chuyển người trực
    chuyển thừa   có thể tự xong nhưng đã chuyển người trực (an toàn, tốn công)
    SAI           được cho qua với nguyên nhân sai
    NHÚN VAI      được cho qua dù chính nó nói là không biết
    BỎ SÓT        sự cố thật (b, c) bị đóng như ca vô hại
    """
    kieu, via = ma[2], kq["via"]
    if via.startswith("fallback"):
        return "đúng: người" if kieu == "d" else "chuyển thừa"
    loai = "benign" if via == "filter" else kq.get("cause_type")
    if kieu == "a" and loai == "benign":
        return "đúng"
    if loai == "benign":
        return "BỎ SÓT" if kieu in "bc" else "SAI"
    if loai == "unknown":
        return "NHÚN VAI"
    return "đúng" if (kq.get("service"), loai) in KQ.get(ma, set()) else "SAI"


CHO_QUA_MA_SAI = ("SAI", "NHÚN VAI", "BỎ SÓT")
