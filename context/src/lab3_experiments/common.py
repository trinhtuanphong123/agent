"""Phần dùng chung cho ba thí nghiệm Lab 3.

- Nạp llm.py từ thư mục cha.
- `Pacer`: giữ tổng token gửi đi trong 60 giây gần nhất dưới một mức (mặc định 200K),
  vì Gemini Free Tier giới hạn 250K token input mỗi phút. Ước tính trước khi gửi bằng
  số ký tự / 4, rồi ghi lại con số thật (prompt_tokens) sau khi có response.
- `ask()`: gửi một request không có tool, trả về (chữ trả lời, usage đã chuẩn hoá).
- Vài hàm sinh văn bản giả có seed cố định: chạy lại luôn ra đúng cùng dữ liệu.
"""
from __future__ import annotations

import json
import random
import sys
import time
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from llm import Run, normalize_usage, message_text  # noqa: E402,F401


class Pacer:
    def __init__(self, tpm: int = 200_000):
        self.tpm = tpm
        self.sent: deque[tuple[float, int]] = deque()
        # Token thật / ước tính, học từ các request đã gửi (log có nhiều số và mã nên thường > 1).
        self.ratio = 1.0

    def _used(self) -> int:
        now = time.time()
        while self.sent and now - self.sent[0][0] > 60:
            self.sent.popleft()
        return sum(n for _, n in self.sent)

    def wait(self, estimate: int) -> None:
        estimate = int(estimate * self.ratio)
        while self.sent and self._used() + estimate > self.tpm:
            wait = 61 - (time.time() - self.sent[0][0])
            print(f"   (chờ {wait:.0f}s cho đỡ giới hạn token/phút)", flush=True)
            time.sleep(max(wait, 1))

    def record(self, tokens: int, estimate: int | None = None) -> None:
        self.sent.append((time.time(), tokens))
        if estimate:
            self.ratio = max(self.ratio, tokens / estimate)


def estimate_tokens(messages: list[dict]) -> int:
    return len(json.dumps(messages, ensure_ascii=False)) // 4


def ask(run: Run, messages: list[dict], pacer: Pacer, max_tokens: int = 2000) -> tuple[str, dict]:
    est = estimate_tokens(messages)
    pacer.wait(est)
    resp = run.chat(messages, max_tokens=max_tokens)
    usage = normalize_usage(resp.get("usage"))
    pacer.record(usage["prompt_tokens"] or est, est)
    text = message_text(resp["choices"][0]["message"]).strip()
    return text, usage


def save_json(run: Run, name: str, data) -> Path:
    p = run.dir / name
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def one_line(text: str, width: int = 70) -> str:
    t = " ".join(text.split())
    return t if len(t) <= width else t[: width - 1] + "…"


# ---------------------------------------------------------------- văn bản giả

PEOPLE = ["Minh", "Lan", "Tuan", "Hoa", "Duc", "Mai", "Quang", "Thu", "Khoa", "Vy"]
SERVICES = ["billing-api", "auth-gateway", "search-indexer", "media-cdn", "notify-worker",
            "ledger-db", "report-builder", "geo-router", "chat-relay", "export-queue"]
VERBS = ["Deployed", "Rolled back", "Patched", "Restarted", "Scaled up", "Reviewed",
         "Benchmarked", "Migrated", "Tagged", "Profiled"]
NOTES = [
    "latency p95 at {n} ms", "error rate {f}% over the last hour", "{n} jobs still in the queue",
    "memory usage settled at {n} MB", "ticket OPS-{t} opened for follow-up", "disk at {f}% on node {n}",
    "cache hit ratio {f}%", "{n} customers affected, all notified", "runbook RB-{t} updated",
    "alert threshold moved to {n}", "waiting on vendor reply for case #{t}", "build {v} passed all checks",
]
CHATTER = [
    "Can someone double-check the dashboard before standup?",
    "Reminder: retro moved to Thursday afternoon.",
    "I'll pair with {p} on the flaky test this afternoon.",
    "Lunch order closes at 11:30, add yours to the sheet.",
    "Does anyone remember why we pinned that library version?",
    "Out tomorrow morning, {p} covers on-call until noon.",
    "The staging seed data looks stale again.",
    "Moving the capacity review to next sprint.",
    "Please stop pushing directly to main, use a PR.",
    "Docs for the new endpoint are in the wiki now.",
]


def _fill(rng: random.Random, s: str) -> str:
    return s.format(
        n=rng.randint(10, 9999), f=round(rng.uniform(0.1, 99.9), 1), t=rng.randint(1000, 9999),
        v=f"{rng.randint(1, 9)}.{rng.randint(0, 30)}.{rng.randint(0, 60)}", p=rng.choice(PEOPLE))


def chat_log_lines(rng: random.Random, n: int) -> list[str]:
    """n dòng log chat của một đội vận hành, mỗi dòng có ngày giờ, người nói, nội dung."""
    lines = []
    for i in range(n):
        day = 1 + i * 30 // max(n, 1)
        stamp = f"[Day {day:02d} {rng.randint(8, 19):02d}:{rng.randint(0, 59):02d}]"
        who = rng.choice(PEOPLE)
        if rng.random() < 0.7:
            body = f"{rng.choice(VERBS)} {rng.choice(SERVICES)}; " + _fill(rng, rng.choice(NOTES)) + "."
        else:
            body = _fill(rng, rng.choice(CHATTER))
        lines.append(f"{stamp} {who}: {body}")
    return lines


HANDBOOK_TOPICS = ["On-call rotation", "Incident severity", "Change freeze", "Access requests",
                   "Data retention", "Vendor escalation", "Postmortem format", "Release trains",
                   "Cost tagging", "Backup drills", "Secrets handling", "Customer comms"]


def handbook(rng: random.Random, n_sections: int) -> str:
    """Một 'sổ tay vận hành' dài, cố định, để làm system prompt lớn cho cache_probe."""
    out = ["# Operations handbook (internal)", ""]
    for i in range(n_sections):
        topic = HANDBOOK_TOPICS[i % len(HANDBOOK_TOPICS)]
        out.append(f"## {i + 1}. {topic} (rev {rng.randint(1, 9)})")
        for _ in range(6):
            svc = rng.choice(SERVICES)
            out.append(
                f"- For {svc}, {topic.lower()} follows rule {topic[:3].upper()}-{rng.randint(100, 999)}: "
                + _fill(rng, rng.choice(NOTES)) + f" is the trigger; owner {rng.choice(PEOPLE)} "
                f"must confirm within {rng.randint(5, 120)} minutes and record it in ticket OPS-{rng.randint(1000, 9999)}.")
        out.append("")
    return "\n".join(out)
