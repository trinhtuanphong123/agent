"""Một "trang web" giả gồm tài liệu của 3 sản phẩm vector database bịa ra.

Trang được sinh tất định từ seed (lần nào cũng giống hệt nhau), không cần mạng. Mỗi trang dài
khoảng 22.000 ký tự (~5.000-6.000 token): phần lớn là chữ độn kỹ thuật, còn vài dữ kiện cần
tìm nằm lọt ở giữa, lẫn với các con số gây nhiễu.

    python fake_web.py                  # liệt kê URL và kích thước từng trang
    python fake_web.py <url>            # in một trang
"""
import random
import sys

PRODUCTS = {
    "kestrel": {
        "name": "Kestrel DB", "domain": "kestrel.example",
        "pro_on_pricing_page": 39, "free_vectors": "100,000",
        "changelog_facts": [
            "Pricing: the Pro plan price changes from $39 to $49 per month for all customers starting "
            "2026-11-01. The public pricing page will be updated in a later release.",
            "Hybrid search (BM25 + dense vectors) is now generally available on every plan.",
        ],
    },
    "marlin": {
        "name": "Marlin Vector", "domain": "marlin.example",
        "pro_on_pricing_page": 59, "free_vectors": "250,000",
        "changelog_facts": [
            "Hybrid search enters public beta. It is not covered by the SLA and is not recommended "
            "for production traffic yet.",
        ],
    },
    "osprey": {
        "name": "Osprey Index", "domain": "osprey.example",
        "pro_on_pricing_page": 45, "free_vectors": "50,000",
        "changelog_facts": [
            "Roadmap update: hybrid search is still planned and is not available in any release yet.",
            "Pricing: the Pro plan price is unchanged at $45 per month.",
        ],
    },
}

PAGES = ["pricing", "docs/limits", "changelog"]
TARGET_CHARS = 22_000

SUBJ = ["The query planner", "The ingestion worker", "Each shard", "The compaction job", "The HNSW index",
        "The write-ahead log", "A read replica", "The metadata store", "The billing service",
        "The API gateway", "The snapshot scheduler", "A namespace", "The quantizer", "The router"]
VERB = ["rebalances", "flushes", "validates", "caches", "re-indexes", "throttles", "replicates",
        "compresses", "streams", "prunes", "batches", "pins"]
OBJ = ["segment files", "pending upserts", "filter predicates", "embedding batches", "tombstoned records",
       "cold partitions", "query plans", "payload indexes", "audit events", "quantized vectors",
       "tenant quotas", "routing tables"]
COND = ["the batch exceeds 512 items", "memory pressure rises above 80%", "a node rejoins the cluster",
        "the TTL expires", "a schema migration is pending", "replication lag passes 2 seconds",
        "the client retries with the same idempotency key", "a snapshot is in progress",
        "the tenant hits its rate limit", "traffic shifts to another region"]
TAIL = ["This behaviour is configurable per collection.", "Operators can override it with an environment flag.",
        "See the operations guide for tuning advice.", "Metrics for this are exposed under /metrics.",
        "The default is safe for most workloads.", "Older clients may observe a short delay.", ""]
TOPICS = ["Index maintenance", "Replication", "Backups and snapshots", "Authentication", "Rate limiting",
          "Observability", "Multi-tenancy", "Data residency", "Client libraries", "Upgrades", "Networking",
          "Consistency model", "Filtering", "Quantization", "Disaster recovery", "Billing details"]


def _paragraph(rng: random.Random) -> str:
    out = []
    for _ in range(rng.randint(4, 6)):
        out.append(f"{rng.choice(SUBJ)} {rng.choice(VERB)} {rng.choice(OBJ)} when {rng.choice(COND)}. "
                   f"{rng.choice(TAIL)}".strip())
    return " ".join(out)


def _distractors(rng: random.Random, name: str) -> list[str]:
    return [
        f"Team seats for {name} cost ${rng.choice([9, 12, 15])} per seat per month on top of the plan price.",
        f"Enterprise contracts for {name} start at ${rng.choice([1200, 1500, 2000]):,} per month.",
        f"Dedicated clusters add ${rng.choice([180, 240, 300])} per node per month.",
        f"The Pro tier raises the vector limit to {rng.choice(['5', '10', '20'])} million vectors per project.",
        f"The maximum vector dimension is {rng.choice(['2,048', '4,096', '8,192'])}.",
    ]


def _facts(p: dict, page: str) -> list[str]:
    if page == "pricing":
        return [f"The Pro plan costs ${p['pro_on_pricing_page']} per month, billed monthly. "
                f"Annual billing gives two months free."]
    if page == "docs/limits":
        return [f"On the Free tier you can store up to {p['free_vectors']} vectors per project. "
                f"Requests above the limit return HTTP 429 until older vectors are deleted."]
    return p["changelog_facts"]


def render(key: str, page: str) -> str:
    p = PRODUCTS[key]
    rng = random.Random(f"{key}/{page}")
    title = {"pricing": "Pricing", "docs/limits": "Limits and quotas", "changelog": "Changelog"}[page]
    blocks: list[str] = []
    facts = _facts(p, page)
    noise = _distractors(rng, p["name"])
    n = 0
    while sum(len(b) for b in blocks) < TARGET_CHARS:
        n += 1
        if page == "changelog":
            head = f"### v4.{40 - n}.{rng.randint(0, 9)} - 2026-{12 - (n // 4) % 12:02d}-{rng.randint(1, 28):02d}"
            items = [f"- {_paragraph(rng)}" for _ in range(rng.randint(1, 3))]
            blocks.append(head + "\n" + "\n".join(items))
        else:
            blocks.append(f"## {n}. {rng.choice(TOPICS)}\n\n{_paragraph(rng)}\n\n{_paragraph(rng)}")
        if noise and rng.random() < 0.35:
            blocks.append(noise.pop())
    # Dữ kiện thật nằm quanh giữa trang
    mid = len(blocks) // 2
    for i, f in enumerate(facts):
        blocks.insert(mid + i * 2, f"- {f}" if page == "changelog" else f)
    header = f"# {p['name']} - {title}\nhttps://{p['domain']}/{page}\n"
    return header + "\n\n".join(blocks) + "\n"


def all_urls() -> dict[str, tuple[str, str]]:
    return {f"https://{p['domain']}/{page}": (k, page) for k, p in PRODUCTS.items() for page in PAGES}


def get(url: str) -> str | None:
    hit = all_urls().get(url.strip().rstrip("/"))
    return render(*hit) if hit else None


def search(query: str) -> list[tuple[str, str]]:
    q = query.lower()
    out = []
    for url, (k, page) in all_urls().items():
        p = PRODUCTS[k]
        words = [k, p["name"].lower(), page.split("/")[-1]]
        if any(w in q for w in words) or not any(x in q for x in PRODUCTS):
            out.append((url, f"{p['name']} - {page}"))
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1:
        print(get(sys.argv[1]) or "404")
    else:
        for url in all_urls():
            print(f"{len(get(url)):>7,} ký tự  {url}")
