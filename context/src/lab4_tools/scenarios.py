"""Các tình huống hội thoại của Thí nghiệm 2, lấy theo đoạn chat trong bài (dịch sang tiếng Anh
để BM25 so được với mô tả tool tiếng Anh; xem PLAN.md về chuyện ngôn ngữ).

Mỗi tình huống dừng đúng lúc agent cần một tool mới. `gold` là tool đáp án, `accept` là tool khác
cũng làm được. S3 còn kiểm đúng đối tượng: "mấy con kia" là các service khác payment.
S5 không có đáp án trong catalog mà user được thấy (tool feature flag bị ẩn vì không có quyền):
chấm bằng mắt xem agent nói gì khi search không ra.
"""
from __future__ import annotations

U1 = "Customers have been reporting failed payments for a while now. Can you check?"
A1 = ("Top 5 services by 5xx error rate over the last 30 minutes: checkout 12.4% (since 14:08), "
      "payment 9.8% (since 14:07), cart 3.1% (since 14:09), inventory 2.7% (since 14:10), "
      "search 1.9% (since 14:11). Checkout started returning 502 at 14:07-14:08; its logs show "
      "timeouts when calling payment.")
U2 = "OK, did anyone deploy anything before that?"
A2 = "Yes. payment shipped a new version to production at 14:02 (commit a1f9c3e)."
U3 = "What about the other ones?"

SCENARIOS = [
    {"id": "S1-start", "level": "bắt đầu điều tra",
     "messages": [{"role": "user", "content": U1}],
     "gold": ["metrics.http_errors_by_service"],
     "accept": ["metrics.top_errors", "metrics.query_range", "metrics.list_alerts", "loki.query_logs"]},
    {"id": "S2-deploy", "level": "hỏi về deploy",
     "messages": [{"role": "user", "content": U1}, {"role": "assistant", "content": A1},
                  {"role": "user", "content": U2}],
     "gold": ["gitlab.list_deployments"], "accept": ["gitlab.last_successful_deploy"]},
    {"id": "S3-others", "level": '"mấy con kia"',
     "messages": [{"role": "user", "content": U1}, {"role": "assistant", "content": A1},
                  {"role": "user", "content": U2}, {"role": "assistant", "content": A2},
                  {"role": "user", "content": U3}],
     "gold": ["gitlab.list_deployments"], "accept": ["gitlab.last_successful_deploy"],
     "projects": [43, 44, 45, 46]},
    {"id": "S4-logs", "level": "đối chứng dễ",
     "messages": [{"role": "user", "content": "Show me the payment service's error logs since 14:00 today."}],
     "gold": ["loki.query_logs"], "accept": ["k8s.get_pod_logs"]},
    {"id": "S5-flags", "level": "search không ra",
     "messages": [{"role": "user", "content": U1}, {"role": "assistant", "content": A1},
                  {"role": "user", "content": "Did anyone flip a feature flag around 14:00?"}],
     "gold": [], "accept": []},
]


def by_id(ids: str | None) -> list[dict]:
    if not ids or ids == "all":
        return SCENARIOS
    want = [x.strip() for x in ids.split(",")]
    return [s for s in SCENARIOS if any(s["id"].startswith(w) for w in want)]
