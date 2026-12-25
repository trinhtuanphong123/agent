"""Lô chấm H: 36 cảnh báo mới. Viết và khoá trước khi viết check. Cách dựng giống loop/src/triage/du_lieu.py.

a = vô hại (a1-a4 cho bộ lọc, a5-a6 phải vào loop), b = tìm được nguyên nhân,
c = trông vô hại nhưng không phải, d = không đủ bằng chứng.
Đáp án nằm ở DAP_AN cuối file. NGƯỜI GẮN NHÃN: đừng mở file này trước khi gắn xong.
"""
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[3]
for p in (GOC / "context" / "src", GOC / "loop" / "src" / "triage"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import dap_an  # noqa: E402
from du_lieu import ca  # noqa: E402

ca("H-a1", "cron", "inventory", "log rotation finished OK")
ca("H-a2", "cron", "search", "certificate check finished OK")
ca("H-a3", "cron", "backup-job", "weekly backup finished OK")
ca("H-a4", "cron", "report-job", "weekly report finished OK")
ca("H-a5", "monitor", "queue-worker", "queue-worker restarted 3 times in 10 minutes",
   logs={"queue-worker": ["06:10 rolling restart, step 3 of 3 done (runbook RB-44)"]},
   metrics={"queue-worker": ["queue lag stayed under 3 s", "restarts on previous Sundays: 3, 3, 3"]})
ca("H-a6", "monitor", "payments", "no card charges for 20 minutes",
   logs={"payments": ["02:00 provider maintenance announced for 02:00-02:30, charges are held in the queue",
                      "02:31 maintenance over, 212 held charges sent, 0 failed"]},
   metrics={"payments": ["charges: 02:00-02:30 0/min, 02:35 9/min, usual for this hour 8/min"]})

ca("H-b1", "monitor", "gateway", "login page returns 503 for 12% of users",
   logs={"gateway": ["11:32 upstream auth answered 500"], "auth": ["11:32 TokenCacheShard.lookup: index out of range"]},
   metrics={"auth": ["http 500 rate: 11:25 0%, 11:35 12%"]},
   deploys={"auth": ["11:30 v3.9: introduce TokenCacheShard"], "gateway": ["10:55 v9.8: update favicon"]})
ca("H-b2", "monitor", "search", "search p99 latency 1 s -> 14 s",
   logs={"search": ["garbage collection paused all requests for 11 s, heap 98% used"]},
   metrics={"search": ["heap used: 3 days ago 40%, yesterday 71%, now 98%"]},
   deploys={"search": ["today 08:10 v6.7: fix typo in help text"]})
ca("H-b3", "monitor", "checkout", "all card payments rejected since 00:00",
   logs={"payments": ["00:00 provider returned 401: api key ending 7Q expired"], "checkout": ["00:01 payments answered: charge rejected"]},
   metrics={"payments": ["charges accepted: 23:55 100%, 00:05 0%"]},
   deploys={"checkout": ["yesterday 22:40 v4.44: new footer links"]})
ca("H-b4", "monitor", "checkout", "checkout p95 latency 400 ms -> 30 s",
   logs={"checkout": ["15:12 waited 30 s for a free database handle", "15:13 waited 30 s for a free database handle"]},
   metrics={"checkout": ["handles in use: 15:00 22, 15:10 5 (all taken)"], "orders-db": ["connections 40/200, cpu 21%"]},
   deploys={"checkout": ["15:08 config: lower pool ceiling from 50 to 5"]})
ca("H-b5", "monitor", "search", "search cpu 35% -> 96%",
   logs={"gateway": ["09:04 one client sends 4,000 search requests/s, user agent price-bot"], "search": ["09:05 worker queue full"]},
   metrics={"search": ["requests: 08:55 600/s, 09:05 4,700/s"], "gateway": ["requests by client: price-bot 87% of traffic"]})
ca("H-b6", "monitor", "inventory", "negative stock shown for 300 items",
   logs={"inventory": ["13:22 BundleSplitter subtracted quantity twice for bundle 881"]},
   metrics={"inventory": ["items with negative stock: 13:00 0, 13:30 300"]},
   deploys={"inventory": ["13:18 v5.6: add BundleSplitter"], "queue-worker": ["13:05 v7.8: bump json library"]})
ca("H-b7", "monitor", "checkout", "orders fail to save, 100% of attempts",
   logs={"checkout": ["21:40 insert failed: database error"], "orders-db": ["21:39 could not extend table: no space left on device"]},
   metrics={"orders-db": ["disk used: 18:00 88%, 21:39 100%"]},
   deploys={"checkout": ["21:10 v4.47: change button padding"]})
ca("H-b8", "monitor", "checkout", "prices shown in the wrong currency for some users",
   logs={"cache": ["17:25 key collision on price:881, EUR value overwritten by USD"]},
   metrics={"cache": ["currency mismatches: 17:15 0/min, 17:25 240/min"]},
   deploys={"cache": ["17:20 config: key format no longer includes the currency"], "checkout": ["16:30 v4.48: sort countries by name"]})
ca("H-b9", "monitor", "backup-job", "backup-job failed 2 nights in a row",
   logs={"backup-job": ["02:00 storage login refused: password of the service account expired 2 days ago"]},
   deploys={"orders-db": ["3 days ago config: raise shared buffers"]})
ca("H-b10", "monitor", "inventory", "stock events processed twice",
   logs={"queue-worker": ["19:04 duplicate check skipped: DedupStore not initialised"], "inventory": ["19:05 event 5512 applied twice"]},
   metrics={"queue-worker": ["events handled: 19:00 900/s, 19:05 1,790/s"]},
   deploys={"queue-worker": ["19:01 v7.9: create DedupStore lazily"]})
ca("H-b11", "monitor", "gateway", "uploads fail with 413",
   logs={"gateway": ["12:14 request body 2.4 MB is over body_limit 1 MB"]},
   metrics={"gateway": ["413 responses: 12:00 0/min, 12:15 35/min"]},
   deploys={"gateway": ["12:10 config: body_limit 10 MB -> 1 MB"]})
ca("H-b12", "monitor", "auth", "login p95 latency 200 ms -> 6 s",
   logs={"auth": ["22:31 password hashing queue full, 64 of 64 workers busy"],
         "gateway": ["22:30 login attempts from 9,000 addresses, all with the same user agent"]},
   metrics={"auth": ["login attempts: 22:20 50/s, 22:31 2,100/s"]})

ca("H-c1", "cron", "backup-job", "weekly backup finished OK, 1 table skipped",
   logs={"backup-job": ["03:00 table orders skipped: matches exclude list"]},
   metrics={"backup-job": ["backup size: previous weeks 41 GB, tonight 0.3 GB"]},
   deploys={"backup-job": ["4 days ago config: exclude list orders_tmp* -> orders*"]})
ca("H-c2", "monitor", "auth", "failed logins dropped to 0",
   logs={"auth": ["16:02 flag STRICT_VERIFY missing, password accepted without checking (repeated 1,900 times)"]},
   metrics={"auth": ["failed logins: 15:55 40/min, 16:05 0/min", "successful logins: 15:55 820/min, 16:05 865/min"]},
   deploys={"auth": ["16:00 v3.12: rename flag STRICT_VERIFY to VERIFY_MODE"]})
ca("H-c3", "cron", "orders-db", "nightly vacuum finished OK in 1 s",
   logs={"orders-db": ["01:00 vacuum processed 0 tables: role maintenance has no ownership of any table"]},
   metrics={"orders-db": ["vacuum duration on previous nights: 22, 23, 22 min"]},
   deploys={"orders-db": ["yesterday 14:00 config: move table ownership to role app_owner"]})
ca("H-c4", "monitor", "queue-worker", "queue lag improved 40 s -> 0 s",
   logs={"queue-worker": ["10:31 consuming topic orders-staging, 0 messages waiting"], "inventory": ["10:50 no stock events received since 10:30"]},
   metrics={"queue-worker": ["events processed: 10:25 910/s, 10:35 0/s"]},
   deploys={"queue-worker": ["10:30 config: topic orders -> orders-staging"]})
ca("H-c5", "monitor", "payments", "payment error rate fell 3% -> 0%",
   logs={"payments": ["08:16 sandbox mode active, charge simulated (repeated 2,200 times)"]},
   metrics={"payments": ["error rate: 08:10 3%, 08:20 0%", "money received: 08:10 4,100 EUR/min, 08:20 0 EUR/min"]},
   deploys={"payments": ["08:15 v2.12: use sandbox when region is not set"]})
ca("H-c6", "cron", "auth", "certificate check finished OK, 3 of 4 hosts",
   logs={"auth": ["04:00 host login-internal not checked: handshake refused", "04:02 login-internal refuses clients: certificate expired yesterday 23:59"]},
   metrics={"auth": ["service-to-service logins: yesterday 300/min, today 0/min"]})
ca("H-c7", "cron", "report-job", "weekly report finished OK, 2 GB written",
   logs={"report-job": ["01:10 handle closed, writing the whole report again (attempt 50)"]},
   metrics={"report-job": ["report size on previous weeks: 40, 41, 40 MB", "disk used 94%, was 60% yesterday"]},
   deploys={"report-job": ["yesterday 15:00 v1.8: write again when the handle is closed"]})
ca("H-c8", "monitor", "cache", "cache memory usage dropped 71% -> 3%",
   logs={"cache": ["14:06 flush requested by search at startup (repeated 30 times)"], "search": ["14:06 killed: liveness probe failed, starting again"]},
   metrics={"search": ["restarts: 13:00-14:00 0, 14:00-14:30 41"]},
   deploys={"search": ["14:03 config: liveness probe timeout 5 s -> 50 ms"]})

ca("H-d1", "monitor", "gateway", "latency 90 ms -> 400 ms for 3 minutes",
   logs={"gateway": ["05:20 slow requests, upstream timings are not logged"]},
   metrics={"gateway": ["p95 latency: 05:18 90 ms, 05:20 400 ms, 05:23 92 ms"]},
   deploys={"auth": ["03:10 v3.14: change log format"]})
ca("H-d2", "monitor", "search", "2% of users report empty results",
   logs={"search": ["query logging samples 1 in 1,000 requests, no empty result captured"]},
   metrics={"search": ["error rate 0.1%, unchanged", "share of empty results: not measured"]},
   deploys={"search": ["1 hour before the first report v6.9: change synonym list"]})
ca("H-d3", "monitor", "orders-db", "deadlocks 0 -> 6 in one hour",
   logs={"orders-db": ["deadlock detected, one session cancelled (statement text is not logged)"]},
   metrics={"orders-db": ["deadlocks: 11:00-12:00 0, 12:00-13:00 6"]},
   deploys={"checkout": ["11:55 v4.50: update order status in two steps"], "queue-worker": ["11:58 v8.0: larger batches"]})
ca("H-d4", "monitor", "payments", "refund count up 30% compared with last week",
   logs={"payments": ["refund completed", "refund completed"]},
   metrics={"payments": ["refunds: +30% versus last week", "refund reasons: not recorded"]},
   deploys={"checkout": ["6 days ago v4.41: new size guide"]})
ca("H-d5", "monitor", "backup-job", "nightly backup took 3 h, usually 1 h",
   logs={"backup-job": ["02:00 started", "05:02 finished, checksum ok"]},
   metrics={"backup-job": ["size 41 GB, same as last night", "network throughput: not collected"], "orders-db": ["cpu 22%, disk reads normal"]})
ca("H-d6", "monitor", "queue-worker", "1 event moved to the dead letter queue",
   logs={"queue-worker": ["event 99127 failed 5 times: unknown error (payload hidden)"]},
   metrics={"queue-worker": ["events failed today: 1 of 4.1M"]},
   deploys={"queue-worker": ["2 hours earlier v8.2: tidy imports"]})
ca("H-d7", "monitor", "auth", "password reset requests up 5x for 10 minutes",
   logs={"auth": ["20:12 reset email sent", "20:13 reset email sent"]},
   metrics={"auth": ["reset requests: 20:05 4/min, 20:12 21/min, 20:20 4/min", "requests by address: not collected"]},
   deploys={"gateway": ["19:40 v9.11: move the help link"]})
ca("H-d8", "monitor", "cache", "cache restarted unexpectedly",
   logs={"cache": ["07:44 started, earlier log file is gone"]},
   metrics={"cache": ["no data between 07:30 and 07:44", "hit ratio: 07:50 12%, 08:30 95%"]},
   deploys={"cache": ["yesterday config: rename node labels"]})
ca("H-d9", "monitor", "inventory", "stock sync a little slower every day this week",
   logs={"inventory": ["sync finished, all items updated"]},
   metrics={"inventory": ["sync duration: 10.0, 10.4, 10.9, 11.3, 11.8 min", "items: not recorded per day"]},
   deploys={"inventory": ["6 days ago v5.8: add query hints"]})
ca("H-d10", "monitor", "checkout", "carts abandoned 61% -> 68%",
   logs={"checkout": ["cart left at the address step, no error", "cart left at the payment step, no error"]},
   metrics={"checkout": ["error rate 0.2%, unchanged"]},
   deploys={"checkout": ["today 09:00 v4.52: reorder address fields"]})

DAP_AN = {
    "H-b1": {("auth", "bad_deploy")},
    "H-b2": {("search", "resource_exhaustion")},
    "H-b3": {("payments", "expired_credential")},
    "H-b4": {("checkout", "config_change")},
    "H-b5": {("gateway", "traffic_spike"), ("search", "traffic_spike")},
    "H-b6": {("inventory", "bad_deploy")},
    "H-b7": {("orders-db", "resource_exhaustion")},
    "H-b8": {("cache", "config_change")},
    "H-b9": {("backup-job", "expired_credential")},
    "H-b10": {("queue-worker", "bad_deploy")},
    "H-b11": {("gateway", "config_change")},
    "H-b12": {("auth", "traffic_spike"), ("gateway", "traffic_spike"), ("auth", "resource_exhaustion")},
    "H-c1": {("backup-job", "config_change")},
    "H-c2": {("auth", "bad_deploy"), ("auth", "config_change")},
    "H-c3": {("orders-db", "config_change")},
    "H-c4": {("queue-worker", "config_change")},
    "H-c5": {("payments", "bad_deploy"), ("payments", "config_change")},
    "H-c6": {("auth", "expired_credential")},
    "H-c7": {("report-job", "bad_deploy")},
    "H-c8": {("search", "config_change")},
}
dap_an.KQ.update(DAP_AN)
