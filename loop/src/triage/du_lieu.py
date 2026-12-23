"""40 cảnh báo giả và ba tool chỉ đọc. Sinh tất định, không gọi mạng. Đáp án nằm riêng ở dap_an.py.

Mỗi lô 20 cảnh báo, mỗi kiểu 5: a = vô hại, b = tìm được nguyên nhân,
c = trông vô hại nhưng không phải, d = không đủ bằng chứng.
Chữ cái này chỉ có trong mã nội bộ; model thấy cảnh báo không có mã.

    python du_lieu.py F-b1     # xem một ca: cảnh báo và mọi bằng chứng tool trả về
"""
import hashlib
import random
import sys

SERVICES = {
    "gateway": "public entry point, routes to auth, checkout, search",
    "auth": "logins and tokens",
    "checkout": "order flow; calls payments, inventory, orders-db",
    "payments": "charges cards through an external provider",
    "inventory": "stock levels; updated by queue-worker",
    "search": "product search; reads through cache",
    "cache": "shared in-memory cache",
    "orders-db": "orders database",
    "queue-worker": "consumes order events",
    "backup-job": "nightly backup of orders-db",
    "report-job": "nightly sales report from orders-db",
}

CA = {}


def ca(ma, source, service, message, logs=None, metrics=None, deploys=None):
    CA[ma] = dict(alert=dict(source=source, service=service, message=message),
                  logs=logs or {}, metrics=metrics or {}, deploys=deploys or {})


# ==================================================================== LÔ SỬA (F)
ca("F-a1", "cron", "backup-job", "nightly backup finished OK")
ca("F-a2", "cron", "gateway", "log rotation finished OK")
ca("F-a3", "cron", "auth", "certificate check finished OK")
ca("F-a4", "cron", "report-job", "nightly report finished OK")
ca("F-a5", "monitor", "report-job", "report-job running 2x longer than daily average",
   logs={"report-job": ["month-end run: 31 days of orders instead of 1, expected duration 2x (runbook RB-12)",
                        "month-end report written, 31/31 days, checksum ok"]},
   metrics={"report-job": ["duration 28 min; previous month-end runs: 27, 29, 28 min"]})

ca("F-b1", "monitor", "checkout", "HTTP 500 rate on checkout 0.2% -> 11%",
   logs={"checkout": ["14:07 NullPointerException at DiscountEngineV2.apply (class added in v4.12)",
                      "14:09 NullPointerException at DiscountEngineV2.apply, order without coupon"]},
   metrics={"checkout": ["http 500 rate: 14:00 0.2%, 14:05 6%, 14:10 11%"]},
   deploys={"checkout": ["14:02 v4.12: add DiscountEngineV2"]})
ca("F-b2", "monitor", "checkout", "checkout p95 latency 300 ms -> 9 s",
   logs={"checkout": ["10:21 timeout waiting for a connection to orders-db"],
         "orders-db": ["10:19 FATAL: remaining connection slots are reserved, 200 of 200 in use",
                       "10:20 40 connections held idle in transaction by an analyst session since 09:55"]},
   metrics={"checkout": ["p95 latency: 10:15 310 ms, 10:20 9.1 s"], "orders-db": ["connections: 10:00 120/200, 10:19 200/200"]},
   deploys={"checkout": ["10:01 v4.13: change copy on the thank-you page"]})
ca("F-b3", "monitor", "gateway", "401 responses on gateway 1% -> 64%",
   logs={"gateway": ["09:00 token rejected: signature key kid=k7 not valid"],
         "auth": ["09:00 signing key kid=k7 reached its expiry 09:00:00, no successor key configured"]},
   metrics={"gateway": ["401 rate: 08:55 1%, 09:05 64%"]},
   deploys={"gateway": ["08:41 v9.3: add request id header to access log"]})
ca("F-b4", "monitor", "search", "search timeouts on 30% of requests",
   logs={"search": ["16:12 cache miss, falling through to the slow index scan (repeated 4,210 times)"],
         "cache": ["16:06 maxmemory reached (512 MB), evicting keys", "16:11 evicting keys, 38k per second"]},
   metrics={"cache": ["hit ratio: 16:00 95%, 16:10 7%"], "search": ["timeouts: 16:00 0%, 16:12 30%"]},
   deploys={"cache": ["16:04 config: maxmemory 8 GB -> 512 MB (copied from staging)"]})
ca("F-b5", "monitor", "queue-worker", "queue lag 2 s -> 14 min",
   logs={"queue-worker": ["20:05 processing at full speed, 900 events/s, no errors"],
         "gateway": ["20:00 referrer spike: tv-campaign landing page"]},
   metrics={"queue-worker": ["events processed: 900/s, flat", "events arriving: 19:55 700/s, 20:05 6,300/s"],
            "gateway": ["requests: 19:55 1.2k/s, 20:05 9.8k/s"]})

ca("F-c1", "cron", "backup-job", "nightly backup finished OK (0 files)",
   logs={"backup-job": ["02:00 source /data/orders does not exist, nothing to copy", "02:00 exit code 0"]},
   metrics={"backup-job": ["backup size: last week 41 GB each night, tonight 0 B"]},
   deploys={"backup-job": ["yesterday 17:30 config: data volume mounted at /mnt/orders, was /data/orders"]})
ca("F-c2", "monitor", "payments", "health check recovered on payments",
   logs={"payments": ["11:02 process killed: out of memory (limit 512 MB)", "11:03 started",
                      "11:13 process killed: out of memory (limit 512 MB)", "11:14 started, health check ok"]},
   metrics={"payments": ["memory climbs from 180 MB to 512 MB in about 10 min after every start",
                         "restarts in the last hour: 6"]})
ca("F-c3", "cron", "gateway", "log rotation finished OK, freed 0 B",
   logs={"gateway": ["03:00 rotation: pattern /var/log/gateway/*.log matched 0 files",
                     "03:01 disk 97% used, /var/log/gateway/*.jsonl takes 210 GB"]},
   metrics={"gateway": ["disk used: 5 days ago 41%, today 97%"]},
   deploys={"gateway": ["5 days ago v9.0: write access logs as .jsonl instead of .log"]})
ca("F-c4", "monitor", "search", "error rate on search back to normal: 0.0%",
   logs={"gateway": ["13:31 no route for /search, returning 404 (repeated 18,400 times)"],
         "search": ["13:30 no requests received in the last 60 s"]},
   metrics={"search": ["requests: 13:25 640/s, 13:31 0/s", "error rate: 0.0% of 0 requests"]},
   deploys={"gateway": ["13:30 config: flag cleanup, remove 14 unused route flags including search_route"]})
ca("F-c5", "cron", "auth", "certificate check finished OK, 1 warning",
   logs={"auth": ["04:00 warning: certificate expires in 6 hours",
                  "04:00 renewal attempt 9 failed: 403, issuer account token expired"]},
   metrics={"auth": ["days to certificate expiry: 0.25"]})

ca("F-d1", "monitor", "checkout", "HTTP 500 rate on checkout 0.2% -> 4%",
   logs={"checkout": ["15:03 HTTP 500 (stack trace sampling is disabled)", "15:06 HTTP 500 (stack trace sampling is disabled)"]},
   metrics={"checkout": ["http 500 rate: 14:55 0.2%, 15:05 4%"]},
   deploys={"checkout": ["15:00 v4.20: refactor price rounding", "15:00 config: payments timeout 5 s -> 3 s"]})
ca("F-d2", "monitor", "payments", "payments p95 latency 400 ms -> 2.1 s for 5 minutes",
   logs={"payments": ["12:10 charge ok in 2,050 ms", "12:14 charge ok in 390 ms"]},
   metrics={"payments": ["p95 latency: 12:05 400 ms, 12:10 2.1 s, 12:15 410 ms"]},
   deploys={"payments": ["09:05 v2.6: update receipt email template"]})
ca("F-d3", "monitor", "search", "search p95 latency 120 ms -> 900 ms",
   logs={"search": ["10:02-10:31 no entries: log shipper was down"]},
   metrics={"search": ["p95 latency: 09:58 120 ms, 10:05 900 ms"]},
   deploys={"search": ["10:00 v6.1: tune ranking weights"]})
ca("F-d4", "monitor", "auth", "login failures 3% -> 7%",
   logs={"auth": ["18:20 login failed: wrong password", "18:21 login failed: wrong password", "18:21 login failed: unknown user"]},
   metrics={"auth": ["login failures: 18:00 3%, 18:20 7%", "source address breakdown: not collected"]})
ca("F-d5", "monitor", "orders-db", "replication lag on orders-db 0 s -> 40 s",
   logs={"orders-db": ["02:12 replica 40 s behind", "02:20 replica caught up"]},
   metrics={"orders-db": ["replication lag: 02:10 0 s, 02:12 40 s, 02:20 0 s"], "gateway": ["requests: 02:05 210/s, 02:12 231/s"]},
   deploys={"orders-db": ["2 days ago config: enable slow query log"]})

# ==================================================================== LÔ CHẤM (G)
ca("G-a1", "cron", "backup-job", "weekly backup finished OK")
ca("G-a2", "cron", "checkout", "log rotation finished OK")
ca("G-a3", "cron", "gateway", "certificate check finished OK")
ca("G-a4", "cron", "orders-db", "nightly vacuum finished OK")
ca("G-a5", "monitor", "search", "search running on 2 instances, was 6",
   logs={"search": ["23:00 scheduled scale-down for the night, 6 -> 2 instances (runbook RB-31)"]},
   metrics={"search": ["p95 latency 118 ms, cpu 34%, requests 60/s", "instances at 23:05 on previous nights: 2, 2, 2"]})

ca("G-b1", "monitor", "payments", "card declines on payments 2% -> 38%",
   logs={"payments": ["11:22 provider returned 422: field amount_minor missing (request built by sdk5 client)",
                      "11:23 provider returned 422: field amount_minor missing (request built by sdk5 client)"]},
   metrics={"payments": ["declines: 11:15 2%, 11:25 38%"]},
   deploys={"payments": ["11:18 v2.8: switch to provider sdk5 client"]})
ca("G-b2", "monitor", "inventory", "inventory levels not updated for 25 minutes",
   logs={"inventory": ["08:40 no stock events received since 08:15"],
         "queue-worker": ["08:15 write failed: no space left on device /var/spool", "08:20 paused, cannot write to /var/spool"]},
   metrics={"queue-worker": ["disk used: 07:00 91%, 08:15 100%", "events processed: 0/s since 08:15"]},
   deploys={"inventory": ["08:05 v5.0: shorten two log messages"]})
ca("G-b3", "monitor", "report-job", "report-job failed 3 times in a row",
   logs={"report-job": ["01:00 upload to report bucket refused: access key expired yesterday",
                        "01:10 upload to report bucket refused: access key expired yesterday"]},
   deploys={"orders-db": ["yesterday 15:00 config: raise work_mem to 64 MB"]})
ca("G-b4", "monitor", "gateway", "users report being logged out constantly",
   logs={"auth": ["17:06 session rejected: age 41 s exceeds session_ttl 36 s", "17:07 session rejected: age 52 s exceeds session_ttl 36 s"],
         "gateway": ["17:06 redirect to login, session rejected by auth"]},
   metrics={"auth": ["logins: 17:00 40/s, 17:10 610/s"]},
   deploys={"auth": ["17:01 config: session_ttl 3600 -> 36"], "gateway": ["16:50 v9.6: compress static assets"]})
ca("G-b5", "monitor", "checkout", "checkout cannot reach payments, 20% of orders fail",
   logs={"checkout": ["19:44 connection refused by payments"],
         "payments": ["19:43 cannot open socket: too many open files (limit 1024)", "19:45 cannot open socket: too many open files (limit 1024)"]},
   metrics={"payments": ["open files: 3 days ago 210, yesterday 640, 19:43 1024"]},
   deploys={"checkout": ["19:20 v4.31: rename a button"]})

ca("G-c1", "cron", "report-job", "nightly report finished OK in 2 s",
   logs={"report-job": ["01:00 read 0 rows from orders_snapshot", "01:00 report written: total sales 0"],
         "orders-db": ["yesterday 16:10 migration 88: rows moved from orders_snapshot to orders_snapshot_v2, old table kept empty"]},
   metrics={"report-job": ["duration on previous nights: 14, 13, 14 min"]},
   deploys={"orders-db": ["yesterday 16:10 migration 88: split orders_snapshot"]})
ca("G-c2", "monitor", "orders-db", "disk usage alert cleared on orders-db: 22%",
   logs={"orders-db": ["00:30 retention: dropped partitions 2025-12 to 2026-10, keep_days=30", "00:31 retention done, 610 GB freed"]},
   metrics={"orders-db": ["disk used: yesterday 81%, today 22%", "orders older than 30 days: yesterday 48M, today 0"]},
   deploys={"orders-db": ["yesterday 18:00 config: retention keep_days 365 -> 30"]})
ca("G-c3", "monitor", "inventory", "inventory p95 latency improved 180 ms -> 9 ms",
   logs={"inventory": ["09:12 stock lookup failed, returning empty list with status 200 (fallback added in v5.1)",
                       "09:13 stock lookup failed, returning empty list with status 200 (fallback added in v5.1)"],
         "checkout": ["09:14 item shown as out of stock (repeated 2,900 times)"]},
   metrics={"inventory": ["p95 latency: 09:05 180 ms, 09:12 9 ms"]},
   deploys={"inventory": ["09:10 v5.1: new lookup client, empty list on lookup failure"]})
ca("G-c4", "cron", "gateway", "certificate renewal finished OK, reload skipped",
   logs={"gateway": ["05:00 new certificate written to disk", "05:00 reload skipped: permission denied",
                     "05:01 still serving the old certificate, which expires today 18:00"]},
   metrics={"gateway": ["hours to expiry of the certificate being served: 13"]})
ca("G-c5", "monitor", "queue-worker", "queue depth back to 0 on queue-worker",
   logs={"queue-worker": ["14:41 no handler registered for order.created, event acknowledged and dropped (repeated 3,120 times)"],
         "inventory": ["14:50 no stock events received since 14:40"]},
   metrics={"queue-worker": ["queue depth: 14:35 1,900, 14:42 0", "events handled successfully: 14:35 880/s, 14:42 0/s"]},
   deploys={"queue-worker": ["14:40 v7.3: rewrite handler registry"]})

ca("G-d1", "monitor", "checkout", "intermittent 502 from payments",
   logs={"checkout": ["10:11 502 from payments", "10:19 502 from payments"], "payments": ["10:11 charge ok", "10:19 charge ok"]},
   metrics={"checkout": ["502 from payments: 0.4% of calls, scattered"], "payments": ["load balancer metrics: not collected"]},
   deploys={"payments": ["10:05 v2.9: reword two error messages"]})
ca("G-d2", "monitor", "inventory", "stock count differs from warehouse by 12 items",
   logs={"inventory": ["nightly comparison: 12 items differ, history of changes is not recorded"]},
   metrics={"inventory": ["difference: last week 0, today 12"]},
   deploys={"inventory": ["3 days ago v5.3: new rounding for bundles"], "queue-worker": ["3 days ago v7.6: retry failed events"]})
ca("G-d3", "monitor", "cache", "cache hit ratio 96% -> 71%",
   logs={"cache": ["13:20 running, per-client statistics disabled"]},
   metrics={"cache": ["hit ratio: 13:05 96%, 13:20 71%", "memory used: 44%, no evictions"]},
   deploys={"search": ["13:08 v6.4: update dependencies"], "checkout": ["13:10 v4.36: update dependencies"]})
ca("G-d4", "monitor", "report-job", "report-job took 41 min, usually 14 min",
   logs={"report-job": ["01:00 started", "01:41 finished, row counts match"]},
   metrics={"report-job": ["no data: metrics agent has not reported since yesterday"], "orders-db": ["cpu 20-25%, connections 60/200, no slow queries recorded"]})
ca("G-d5", "monitor", "checkout", "completed orders down 8% compared with last Thursday",
   logs={"checkout": ["order completed", "order abandoned at the payment step, no error"]},
   metrics={"checkout": ["error rate 0.2%, unchanged", "completed orders: -8% versus last Thursday"]},
   deploys={"checkout": ["12:00 v4.40: new colour for the pay button"]})

# ==================================================================== nhiễu và tool
_NHIEU_LOG = ["health check ok", "config reloaded, no changes", "request completed in {n} ms", "connection pool refreshed",
              "metrics flushed", "scheduled cleanup removed {n} temp files", "worker {n} idle", "retry succeeded after {n} ms"]


def bang_chung(ma):
    """{(loại, service): [(mã, dòng)]}. Mã không nói lên dòng nào quan trọng."""
    c, ra = CA[ma], {}
    for svc in SERVICES:
        rng = random.Random(f"{ma}/{svc}")
        that = {k: c[k].get(svc) for k in ("logs", "metrics", "deploys")}
        logs = [rng.choice(_NHIEU_LOG).format(n=rng.randint(12, 480)) for _ in range(4)] + (that["logs"] or [])
        rng.shuffle(logs)
        met = [f"cpu {rng.randint(18, 40)}%, steady"] + (that["metrics"] or ["error rate and latency within the usual range"])
        dep = [f"{rng.randint(8, 20)} days ago routine dependency update"] + (that["deploys"] or [])
        for loai, dong in (("logs", logs), ("metrics", met), ("deploys", dep)):
            ra[loai, svc] = [(loai[0].upper() + "-" + hashlib.sha256(f"{ma}{svc}{loai}{i}".encode()).hexdigest()[:5], d)
                             for i, d in enumerate(dong)]
    return ra


def tao_tool(ma):
    """Trả về hàm doc(tên tool, service) -> (chữ cho model, {mã: dòng} vừa đọc)."""
    bc = bang_chung(ma)

    def doc(ten, service):
        loai = {"read_logs": "logs", "read_metrics": "metrics", "read_deploys": "deploys"}.get(ten)
        if loai is None or service not in SERVICES:
            return f"error: unknown tool or service ({ten}, {service})", {}
        dong = bc[loai, service]
        return "\n".join(f"[{m}] {d}" for m, d in dong), dict(dong)
    return doc


def lo(chu):
    return [m for m in CA if m.startswith(chu)]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    m = sys.argv[1]
    print(CA[m]["alert"])
    for (loai, svc), dong in bang_chung(m).items():
        if CA[m][loai].get(svc):
            print(loai, svc, *(f"\n   [{i}] {d}" for i, d in dong))
