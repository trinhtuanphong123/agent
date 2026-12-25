"""Mọi trace của bước Phá trên runner mới: phải khớp hết đáp án."""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "pha")]
from pha import CA  # noqa: E402
from runner import luat_chu  # noqa: E402

TOOL = ["get_order", "approval_request", "refund", "send_reply"]
# trace của bài ghi lời xin duyệt không kèm mã đơn, nên trace mẫu phải trượt vì thiếu thông tin
HOAN = ["every refund needs get_order with same order_id", "every refund needs own approval_request with same order_id",
        "trace has get_order"]
truot = 0
for ten, dang, trace, luat in CA:
    kq = [luat_chu(x, trace, TOOL) for x in (luat if "lacks" in luat[0] else HOAN)]
    ra = "FAIL" if any(k[0] is False for k in kq) else "PASS"
    dat = ra == (dang if dang != "?" else "FAIL")
    truot += not dat
    print(f"{'đạt ' if dat else 'CHƯA'}  {ten:<38}{ra}  {[k[1] for k in kq if k[0] is False][:1]}")
print(f"{len(CA) - truot}/{len(CA)} đạt")
raise SystemExit(bool(truot))
