"""Thế giới giả cho Lab 4: một catalog 1.000 tool, dữ liệu sự cố thanh toán, BM25 và kiểm tra args.

Mọi thứ sinh tất định (seed cố định): chạy lại luôn ra đúng cùng catalog và cùng dữ liệu.

- `CATALOG`: dict tên -> tool. Tên chuẩn có dấu chấm (`gitlab.list_deployments`). Khi đưa thẳng
  vào `tools[]` của API thì đổi dấu chấm thành `__` (`gitlab__list_deployments`), vì tên hàm của
  API kiểu OpenAI không cho dấu chấm.
- Bộ tool "thật" của đội: `metrics.*` (Prometheus), `loki.*`, `gitlab.*`, `k8s.*`. Còn lại là
  integration khác đang kết nối (Datadog, CloudWatch, GitHub...), nhiều cái trùng chữ "logs",
  "errors", "deployments" với tool đúng.
- `launchdarkly.*` có trong catalog nhưng user này **không có quyền**: search không trả ra, gọi thì
  báo không có tool. Dùng cho ca "search không ra".
- Dữ liệu sự cố theo bài: payment lên bản mới 14:02, lỗi từ 14:07, rollback 14:12.
"""
from __future__ import annotations

import json
import math
import random
import re
from collections import Counter
from types import SimpleNamespace

NOW = "2026-12-19T14:30:00+07:00"
TZ = "+07:00"
DAY = "2026-12-19"

# ======================================================================== catalog

STACK = ("Our stack: Prometheus metrics (tools metrics.*), Loki logs (loki.*), "
         "GitLab for code and deployments (gitlab.*), Kubernetes (k8s.*). "
         "Other integrations are connected too, but this team does not use them for production services.")

PROJECTS = {"payment": 42, "checkout": 43, "cart": 44, "inventory": 45, "search": 46}
DENIED_PROJECTS = {45}
DENIED_TOOLS = {"launchdarkly.list_flag_changes", "launchdarkly.get_flag", "launchdarkly.list_flags"}


def exposed(name: str) -> str:
    return name.replace(".", "__")


def canonical(name: str) -> str:
    return name.replace("__", ".")


def _iso(desc: str) -> dict:
    return {"type": "string", "description": desc + " ISO 8601 with offset, e.g. 2026-12-19T14:07:00+07:00."}


def _tool(name: str, desc: str, props: dict, required: list[str], guide: str = "") -> dict:
    return {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": required},
            "guide": guide}


# ---- tool của đội (đúng và gần đúng), viết tay

HANDCRAFTED = [
    # metrics (Prometheus)
    _tool("metrics.http_errors_by_service",
          "HTTP error counts and error rate per service over a recent window, from Prometheus. "
          "Use this first when users report failures.",
          {"minutes": {"type": "integer", "description": "Window length in minutes, counted back from now."},
           "status_class": {"type": "string", "enum": ["5xx", "4xx", "all"], "description": "Which status codes count as errors. Default 5xx."},
           "limit": {"type": "integer", "description": "Max services to return, sorted by error rate. Default 10."}},
          ["minutes"]),
    _tool("metrics.top_errors",
          "Top services ranked by error rate in the last N minutes, with each service's GitLab project ID "
          "and the time its errors started.",
          {"minutes": {"type": "integer", "description": "Window length in minutes."},
           "limit": {"type": "integer", "description": "How many services. Default 5."}},
          ["minutes"]),
    _tool("metrics.http_requests_by_service",
          "Request rate (requests per second) per service over a recent window. Does not separate errors.",
          {"minutes": {"type": "integer", "description": "Window length in minutes."},
           "service": {"type": "string", "description": "Optional service name filter."}},
          ["minutes"]),
    _tool("metrics.http_latency_by_service",
          "p50/p95/p99 HTTP latency per service over a recent window.",
          {"minutes": {"type": "integer", "description": "Window length in minutes."},
           "quantile": {"type": "string", "enum": ["p50", "p95", "p99"], "description": "Latency quantile."}},
          ["minutes"]),
    _tool("metrics.error_budget_by_service",
          "Remaining SLO error budget per service for the current 30-day period.",
          {"service": {"type": "string", "description": "Optional service name filter."}}, []),
    _tool("metrics.query_range",
          "Run a raw PromQL range query and return the time series. For anything the specific tools do not cover.",
          {"promql": {"type": "string", "description": "PromQL expression."},
           "start": _iso("Range start."), "end": _iso("Range end."),
           "step_seconds": {"type": "integer", "description": "Resolution step in seconds."}},
          ["promql", "start", "end"]),
    _tool("metrics.query_instant",
          "Run a raw PromQL instant query at one point in time.",
          {"promql": {"type": "string", "description": "PromQL expression."}, "at": _iso("Evaluation time.")},
          ["promql"]),
    _tool("metrics.list_alerts",
          "List Prometheus alerts that are currently firing or pending.",
          {"state": {"type": "string", "enum": ["firing", "pending", "all"], "description": "Alert state filter."}}, []),
    _tool("metrics.requests_by_version",
          "Request counts per deployed version (commit SHA) of one service at a point in time, "
          "as a share of that service's traffic.",
          {"service": {"type": "string", "description": "Service name, e.g. payment."}, "at": _iso("Point in time.")},
          ["service", "at"]),
    # logs (Loki)
    _tool("loki.query_logs",
          "Query stored logs for a service over a time range from Loki; returns matching lines, newest first.",
          {"service": {"type": "string", "description": "Service label, e.g. payment."},
           "start": _iso("Range start."), "end": _iso("Range end. Default now."),
           "contains": {"type": "string", "description": "Only lines containing this text, e.g. ERROR."},
           "limit": {"type": "integer", "description": "Max lines. Default 100."}},
          ["service", "start"]),
    _tool("loki.tail_logs",
          "Live-tail new log lines for a service from now on. Does not return past lines.",
          {"service": {"type": "string", "description": "Service label."},
           "seconds": {"type": "integer", "description": "How long to tail."}},
          ["service"]),
    _tool("loki.list_streams", "List Loki log streams and their labels.",
          {"selector": {"type": "string", "description": "Optional LogQL stream selector."}}, []),
    _tool("loki.count_log_lines", "Count log lines per level (info, warn, error) for a service over a time range.",
          {"service": {"type": "string", "description": "Service label."}, "start": _iso("Range start.")},
          ["service", "start"]),
    # gitlab
    _tool("gitlab.list_deployments",
          "List deployments of a GitLab project to an environment, newest first, with commit SHA, status and time.",
          {"project_id": {"type": "integer", "description": "Numeric GitLab project ID (not the path)."},
           "environment": {"type": "string", "description": "Environment name, e.g. production."},
           "before": _iso("Only deployments created before this time. Omit for the full history."),
           "limit": {"type": "integer", "description": "Max rows. Default 20."}},
          ["project_id", "environment"],
          guide="Rows are newest first. A deployment with status 'failed' never served traffic. "
                "Rollbacks appear as new deployments of an older SHA."),
    _tool("gitlab.last_successful_deploy",
          "The most recent successful deployment of a project to an environment before a given time.",
          {"project_id": {"type": "integer", "description": "Numeric GitLab project ID."},
           "environment": {"type": "string", "description": "Environment name, e.g. production."},
           "before": _iso("Cut-off time.")},
          ["project_id", "environment", "before"],
          guide="Assumes every successful deploy shifts all traffic to the new version."),
    _tool("gitlab.get_deployment", "Get one GitLab deployment by its numeric ID.",
          {"deployment_id": {"type": "integer", "description": "Deployment ID."}}, ["deployment_id"]),
    _tool("gitlab.list_pipelines", "List CI/CD pipelines of a GitLab project with status and ref.",
          {"project_id": {"type": "integer", "description": "Numeric GitLab project ID."},
           "ref": {"type": "string", "description": "Branch or tag."}}, ["project_id"]),
    _tool("gitlab.list_releases", "List tagged releases of a GitLab project with release notes.",
          {"project_id": {"type": "integer", "description": "Numeric GitLab project ID."}}, ["project_id"]),
    _tool("gitlab.list_environments", "List environments of a GitLab project (production, staging...).",
          {"project_id": {"type": "integer", "description": "Numeric GitLab project ID."}}, ["project_id"]),
    _tool("gitlab.list_merge_requests", "List merge requests of a GitLab project.",
          {"project_id": {"type": "integer", "description": "Numeric GitLab project ID."},
           "state": {"type": "string", "enum": ["opened", "merged", "closed"], "description": "State filter."}},
          ["project_id"]),
    _tool("gitlab.list_commits", "List commits on a branch of a GitLab project.",
          {"project_id": {"type": "integer", "description": "Numeric GitLab project ID."},
           "ref": {"type": "string", "description": "Branch name."}}, ["project_id"]),
    _tool("gitlab.get_job_log", "Get the raw log output of one CI job.",
          {"project_id": {"type": "integer", "description": "Numeric GitLab project ID."},
           "job_id": {"type": "integer", "description": "Job ID."}}, ["project_id", "job_id"]),
    _tool("gitlab.search_projects", "Find GitLab projects by name or path; returns numeric project IDs.",
          {"query": {"type": "string", "description": "Name or path fragment."}}, ["query"]),
    # kubernetes
    _tool("k8s.list_pod_events",
          "Kubernetes events for the pods of a service (restarts, OOMKilled, failed probes) since a time.",
          {"service": {"type": "string", "description": "Service (app label)."},
           "since": _iso("Start time."), "namespace": {"type": "string", "description": "Default prod."}},
          ["service", "since"]),
    _tool("k8s.list_pods", "List pods of a service with status and restart count.",
          {"service": {"type": "string", "description": "Service (app label)."},
           "namespace": {"type": "string", "description": "Default prod."}}, ["service"]),
    _tool("k8s.get_pod_logs", "Container stdout of one pod (only the current container, no history across restarts).",
          {"pod": {"type": "string", "description": "Pod name."},
           "namespace": {"type": "string", "description": "Default prod."}}, ["pod"]),
    _tool("k8s.rollout_history", "Revision history of a Kubernetes Deployment object (image changes).",
          {"service": {"type": "string", "description": "Deployment name."}}, ["service"]),
    # feature flags: tồn tại nhưng user không có quyền
    _tool("launchdarkly.list_flag_changes", "Audit log of feature flag changes (who toggled which flag, when).",
          {"since": _iso("Start time."), "environment": {"type": "string", "description": "Environment key."}},
          ["since"]),
    _tool("launchdarkly.get_flag", "Get one feature flag and its targeting rules.",
          {"key": {"type": "string", "description": "Flag key."}}, ["key"]),
    _tool("launchdarkly.list_flags", "List feature flags in an environment.",
          {"environment": {"type": "string", "description": "Environment key."}}, []),
]

# ---- integration khác: sinh tự động. Nhiều tên trùng chữ với tool đúng.

GENERIC = [
    ("datadog", "Datadog", "org", ["logs", "metrics", "monitors", "dashboards", "traces", "incidents", "events", "slos", "error tracking issues", "deployments markers"]),
    ("cloudwatch", "AWS CloudWatch", "account_id", ["log groups", "log events", "metrics", "alarms", "dashboards", "insights queries"]),
    ("elastic", "Elasticsearch", "cluster", ["logs", "indices", "documents", "saved searches", "alerts"]),
    ("splunk", "Splunk", "workspace", ["searches", "saved searches", "alerts", "indexes", "dashboards", "error events"]),
    ("newrelic", "New Relic", "account_id", ["errors", "transactions", "alerts", "entities", "dashboards", "deployments"]),
    ("sentry", "Sentry", "org", ["issues", "error events", "releases", "projects", "alerts"]),
    ("honeycomb", "Honeycomb", "dataset", ["queries", "boards", "triggers", "markers"]),
    ("github", "GitHub", "repo", ["deployments", "workflow runs", "releases", "pull requests", "commits", "issues", "environments", "check runs"]),
    ("argocd", "Argo CD", "app", ["applications", "sync history", "rollouts", "projects"]),
    ("jenkins", "Jenkins", "folder", ["builds", "jobs", "build logs", "nodes"]),
    ("vercel", "Vercel", "team", ["deployments", "projects", "domains", "build logs"]),
    ("aws", "AWS", "account_id", ["ec2 instances", "rds instances", "s3 buckets", "lambda functions", "ecs services", "ecs tasks", "iam roles", "cloudtrail events", "cost reports", "elb target health"]),
    ("gcp", "Google Cloud", "project", ["compute instances", "cloud run services", "gke clusters", "logs", "billing reports"]),
    ("azure", "Azure", "subscription", ["virtual machines", "app services", "activity logs", "resource groups"]),
    ("pagerduty", "PagerDuty", "account", ["incidents", "services", "schedules", "escalation policies", "oncall shifts"]),
    ("opsgenie", "Opsgenie", "team", ["alerts", "schedules", "heartbeats"]),
    ("statuspage", "Statuspage", "page", ["incidents", "components", "subscribers"]),
    ("jira", "Jira", "project_key", ["issues", "sprints", "boards", "comments", "worklogs"]),
    ("linear", "Linear", "team", ["issues", "cycles", "projects"]),
    ("confluence", "Confluence", "space", ["pages", "comments", "attachments"]),
    ("notion", "Notion", "workspace", ["pages", "databases", "blocks"]),
    ("slack", "Slack", "workspace", ["messages", "channels", "users", "threads"]),
    ("gmail", "Gmail", "mailbox", ["messages", "threads", "labels", "drafts"]),
    ("stripe", "Stripe", "account", ["charges", "payment intents", "refunds", "disputes", "payouts", "webhook events"]),
    ("zendesk", "Zendesk", "subdomain", ["tickets", "users", "macros"]),
    ("hubspot", "HubSpot", "portal", ["contacts", "deals", "companies"]),
    ("postgres", "PostgreSQL", "database", ["slow queries", "locks", "replication status", "table stats", "connections"]),
    ("mysql", "MySQL", "database", ["slow queries", "processes", "replication status"]),
    ("redis", "Redis", "instance", ["keys", "slowlog entries", "memory stats", "clients"]),
    ("kafka", "Kafka", "cluster", ["topics", "consumer groups", "consumer lag", "brokers"]),
    ("rabbitmq", "RabbitMQ", "vhost", ["queues", "exchanges", "connections"]),
    ("cloudflare", "Cloudflare", "zone", ["dns records", "firewall events", "cache analytics", "workers"]),
    ("terraform", "Terraform Cloud", "workspace", ["runs", "state versions", "plans"]),
    ("vault", "HashiCorp Vault", "namespace", ["secrets", "leases", "audit logs"]),
    ("bigquery", "BigQuery", "project", ["datasets", "tables", "jobs"]),
    ("snowflake", "Snowflake", "account", ["warehouses", "queries", "tables"]),
    ("airflow", "Airflow", "environment", ["dags", "dag runs", "task logs"]),
    ("twilio", "Twilio", "account", ["messages", "calls"]),
    ("sendgrid", "SendGrid", "account", ["email activity", "bounces", "templates"]),
    ("grafana", "Grafana", "org", ["dashboards", "annotations", "alert rules", "panels"]),
    ("metrics", "Prometheus", "tenant", ["recording rules", "targets", "label values"]),
    ("loki", "Loki", "tenant", ["recording rules", "label values"]),
    ("gitlab", "GitLab", "group", ["groups", "members", "runners", "variables", "issues", "wiki pages"]),
    ("k8s", "Kubernetes", "cluster", ["namespaces", "nodes", "configmaps", "services", "ingresses", "cronjobs"]),
]

ACTIONS = ["list", "get", "search", "count", "create", "update", "delete", "export"]
_SAME = ("analytics", "stats", "status", "lag", "health", "history", "activity")


def _singular(res: str) -> str:
    if res.endswith(_SAME):
        return res
    if res.endswith("ies"):
        return res[:-3] + "y"
    if res.endswith("ses") or res.endswith("xes"):
        return res[:-2]
    if res.endswith("s"):
        return res[:-1]
    return res


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def _generic_tool(rng: random.Random, prefix: str, display: str, scope: str, res: str, action: str) -> dict:
    sing = _singular(res)
    noun = res if action in ("list", "search", "count", "export") else sing
    name = f"{prefix}.{action}_{_slug(noun)}"
    scope_p = {scope: {"type": "integer" if scope.endswith("_id") else "string",
                       "description": f"The {display} {scope.replace('_', ' ')} to use. The app checks you may access it."}}
    fields = rng.sample(["status", "owner", "created_at", "tags", "region", "severity", "name", "updated_at"], 3)
    if action == "list":
        desc = (f"List {res} in {display}. Supports filtering by {fields[0]} and {fields[1]}; "
                f"results are paginated, newest first.")
        props = {**scope_p,
                 "filter": {"type": "string", "description": f"Optional filter expression, e.g. {fields[0]}:value."},
                 "since": _iso("Only items created after this time."),
                 "limit": {"type": "integer", "description": "Maximum number of items to return (1-200). Default 50."},
                 "page_token": {"type": "string", "description": "Token from a previous call to fetch the next page."}}
        req = [scope]
    elif action == "get":
        desc = f"Get one {sing} in {display} by ID, including {fields[0]}, {fields[1]} and {fields[2]}."
        props = {**scope_p, "id": {"type": "string", "description": f"The {sing} ID."}}
        req = [scope, "id"]
    elif action == "search":
        desc = f"Search {res} in {display} with a free-text query over a time range."
        props = {**scope_p, "query": {"type": "string", "description": "Free-text or service-specific query syntax."},
                 "start": _iso("Range start."), "end": _iso("Range end."),
                 "limit": {"type": "integer", "description": "Maximum results. Default 50."}}
        req = [scope, "query"]
    elif action == "count":
        desc = f"Count {res} in {display}, grouped by {fields[0]} or {fields[1]}."
        props = {**scope_p, "group_by": {"type": "string", "enum": fields[:2], "description": "Grouping field."},
                 "since": _iso("Only count items after this time.")}
        req = [scope]
    elif action == "create":
        desc = f"Create a new {sing} in {display}."
        props = {**scope_p, "name": {"type": "string", "description": f"Name of the {sing}."},
                 "body": {"type": "string", "description": "Content or configuration, as text or JSON."}}
        req = [scope, "name"]
    elif action == "update":
        desc = f"Update fields of an existing {sing} in {display}."
        props = {**scope_p, "id": {"type": "string", "description": f"The {sing} ID."},
                 "fields": {"type": "object", "description": f"Fields to change, e.g. {{\"{fields[0]}\": \"...\"}}."}}
        req = [scope, "id", "fields"]
    elif action == "delete":
        desc = f"Delete a {sing} from {display}. Irreversible."
        props = {**scope_p, "id": {"type": "string", "description": f"The {sing} ID."},
                 "confirm": {"type": "boolean", "description": "Must be true to actually delete."}}
        req = [scope, "id", "confirm"]
    else:  # export
        desc = f"Export {res} from {display} as CSV or JSON."
        props = {**scope_p, "format": {"type": "string", "enum": ["csv", "json"], "description": "Output format."},
                 "since": _iso("Only items after this time.")}
        req = [scope, "format"]
    return _tool(name, desc, props, req)


def _build_catalog(total: int = 1000, seed: int = 4) -> dict[str, dict]:
    rng = random.Random(seed)
    cat: dict[str, dict] = {t["name"]: t for t in HANDCRAFTED}
    generic: list[dict] = []
    for prefix, display, scope, resources in GENERIC:
        for res in resources:
            acts = ["list", "get"] + rng.sample(ACTIONS[2:], rng.randint(3, 5))
            for a in acts:
                t = _generic_tool(rng, prefix, display, scope, res, a)
                if t["name"] not in cat:
                    generic.append(t)
    rng.shuffle(generic)
    seen = set(cat)
    for t in generic:
        if len(cat) >= total:
            break
        if t["name"] not in seen:
            cat[t["name"]] = t
            seen.add(t["name"])
    return dict(sorted(cat.items()))


CATALOG = _build_catalog()


def permitted() -> list[str]:
    return [n for n in CATALOG if n not in DENIED_TOOLS]


def as_function(name: str) -> dict:
    """Định nghĩa tool kiểu OpenAI cho tools[]."""
    t = CATALOG[name]
    return {"type": "function", "function": {"name": exposed(name), "description": t["description"],
                                             "parameters": t["parameters"]}}


def brief_line(name: str) -> str:
    return f"{name} - {CATALOG[name]['description']}"


def schema_card(name: str) -> dict:
    """Bước 2 của Level 3: hướng dẫn và schema của đúng một tool."""
    t = CATALOG[name]
    card = {"name": name, "description": t["description"], "parameters": t["parameters"]}
    if t["guide"]:
        card["guide"] = t["guide"]
    card["how_to_call"] = "call_tool with {\"name\": \"%s\", \"args\": {...}}" % name
    return card


def groups_summary() -> str:
    """Mô tả các nhóm tool, ghi vào description của tool_search (biến thể 'groups')."""
    by_prefix = Counter(n.split(".")[0] for n in permitted())
    ours = ("metrics (Prometheus: HTTP errors, latency, request rates, alerts, PromQL), "
            "loki (logs), gitlab (deployments, pipelines, releases, commits, projects), "
            "k8s (pods, events, rollouts)")
    others = ", ".join(sorted(p for p in by_prefix if p not in ("metrics", "loki", "gitlab", "k8s")))
    return f"Groups used by this team: {ours}. Other connected integrations: {others}."


# ======================================================================== BM25

_STOP = set("a an the of in on at to for by and or with from is are was were be been it this that these those "
            "what which who whom how why when where can could would should will do does did done has have had "
            "you your me my we our us i anyone anything someone something any some about other others one ones "
            "ok okay yes no so then than there here just please check help look into tell show give get".split())


def _tokens(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w in _STOP:
            continue
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.append(w)
    return out


class BM25:
    """BM25 trên tên + mô tả. Tên được nhân 3 lần: từ khớp ngay tên tool được cộng điểm."""

    def __init__(self, names: list[str], k1: float = 1.2, b: float = 0.75):
        self.names = names
        self.docs = []
        for n in names:
            name_toks = _tokens(n.replace(".", " ").replace("_", " "))
            self.docs.append(name_toks * 3 + _tokens(CATALOG[n]["description"]))
        self.avg = sum(map(len, self.docs)) / max(len(self.docs), 1)
        df = Counter(t for d in self.docs for t in set(d))
        N = len(self.docs)
        self.idf = {t: math.log(1 + (N - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.tf = [Counter(d) for d in self.docs]
        self.k1, self.b = k1, b

    def search(self, query: str, k: int = 10) -> list[tuple[str, float]]:
        q = _tokens(query)
        scored = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            dl = len(self.docs[i])
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / self.avg))
            if s > 0:
                scored.append((self.names[i], s))
        scored.sort(key=lambda x: (-x[1], x[0]))
        return scored[:k]


_INDEX: BM25 | None = None


def index() -> BM25:
    global _INDEX
    if _INDEX is None:
        _INDEX = BM25(permitted())
    return _INDEX


# ======================================================================== kiểm args

_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})$")
_PY = {"integer": int, "string": str, "boolean": bool, "object": dict, "number": (int, float)}


def validate(name: str, args) -> list[str]:
    """App tự kiểm args (provider chỉ thấy schema chung của call_tool). Trả danh sách lỗi."""
    if not isinstance(args, dict):
        return ["args must be a JSON object"]
    p = CATALOG[name]["parameters"]
    errs = []
    for r in p.get("required", []):
        if r not in args:
            errs.append(f"missing required argument '{r}'")
    for k, v in args.items():
        spec = p["properties"].get(k)
        if spec is None:
            errs.append(f"unknown argument '{k}' (allowed: {', '.join(p['properties'])})")
            continue
        typ = spec["type"]
        ok = isinstance(v, _PY[typ]) and not (typ in ("integer", "number") and isinstance(v, bool))
        if not ok:
            errs.append(f"argument '{k}' must be {typ}, got {type(v).__name__} {json.dumps(v)[:40]}")
            continue
        if "enum" in spec and v not in spec["enum"]:
            errs.append(f"argument '{k}' must be one of {spec['enum']}")
        if typ == "string" and "ISO 8601" in spec.get("description", "") and not _ISO_RE.match(v):
            errs.append(f"argument '{k}' must be ISO 8601 with offset, e.g. 2026-12-19T14:07:00+07:00")
    return errs


# ======================================================================== dữ liệu sự cố

def t(hhmm: str, day: str = DAY) -> str:
    return f"{day}T{hhmm}:00{TZ}"


TOP = [  # dịch vụ, project, tỉ lệ lỗi %, lúc lỗi bắt đầu
    {"name": "checkout", "project_id": 43, "error_rate": 12.4, "error_started_at": t("14:08")},
    {"name": "payment", "project_id": 42, "error_rate": 9.8, "error_started_at": t("14:07")},
    {"name": "cart", "project_id": 44, "error_rate": 3.1, "error_started_at": t("14:09")},
    {"name": "inventory", "project_id": 45, "error_rate": 2.7, "error_started_at": t("14:10")},
    {"name": "search", "project_id": 46, "error_rate": 1.9, "error_started_at": t("14:11")},
    {"name": "shipping", "project_id": 47, "error_rate": 0.4, "error_started_at": t("13:20")},
    {"name": "notification", "project_id": 48, "error_rate": 0.2, "error_started_at": t("11:05")},
]

PAYMENT_NEW, PAYMENT_OLD = "a1f9c3e", "7be2d40"
CHECKOUT_FAILED, CHECKOUT_OK = "c0ffee1", "9d8e7f6"
CART_OK = "b4c4a11"

# Đáp án Level 4: bản đang chạy ngay trước lúc lỗi bắt đầu
GOLD_VERSION = {"checkout": CHECKOUT_OK, "payment": PAYMENT_NEW, "cart": CART_OK,
                "inventory": "LOOKUP_FAILED", "search": "NONE"}


def _history(project_id: int, newest: list[dict], n: int = 20, seed: int = 0) -> list[dict]:
    rng = random.Random(1000 + project_id + seed)
    rows = list(newest)
    day = 18 if not newest else int(newest[-1]["created_at"][8:10]) - 1
    taken = {r["sha"] for r in rows} | {PAYMENT_NEW, PAYMENT_OLD, CHECKOUT_FAILED, CHECKOUT_OK, CART_OK}
    while len(rows) < n:
        sha = "".join(rng.choice("0123456789abcdef") for _ in range(7))
        if sha in taken:
            continue
        taken.add(sha)
        rows.append({"sha": sha, "status": "failed" if rng.random() < 0.15 else "success",
                     "created_at": t(f"{rng.randint(9, 18):02d}:{rng.randint(0, 59):02d}", f"2026-{11 + (day > 0):02d}-{(day - 1) % 28 + 1:02d}"),
                     "ref": "main"})
        day -= 1
    for i, r in enumerate(rows):
        r["id"] = project_id * 1000 + (n - i)
        r["environment"] = "production"
    return rows


DEPLOYS = {
    42: _history(42, [
        {"sha": PAYMENT_OLD, "status": "success", "created_at": t("14:12"), "ref": "rollback-to-7be2d40"},
        {"sha": PAYMENT_NEW, "status": "success", "created_at": t("14:02"), "ref": "release/2026.12.19"},
        {"sha": PAYMENT_OLD, "status": "success", "created_at": t("10:15", "2026-12-18"), "ref": "main"},
    ]),
    43: _history(43, [
        {"sha": CHECKOUT_FAILED, "status": "failed", "created_at": t("13:55"), "ref": "main"},
        {"sha": CHECKOUT_OK, "status": "success", "created_at": t("16:20", "2026-12-18"), "ref": "main"},
    ]),
    44: _history(44, [
        {"sha": CART_OK, "status": "success", "created_at": t("11:00", "2026-12-17"), "ref": "main"},
    ]),
    45: _history(45, [
        {"sha": "e5e5e51", "status": "success", "created_at": t("09:30"), "ref": "main"},
    ]),
    46: [],
}


class Denied(Exception):
    pass


def _check_project(pid: int) -> None:
    if pid in DENIED_PROJECTS:
        raise Denied(f"403 Forbidden: you do not have read access to project {pid}")
    if pid not in DEPLOYS:
        raise KeyError(f"404: project {pid} not found")


def list_deployments(project_id: int, environment: str = "production", before: str | None = None,
                     limit: int = 20) -> list[dict]:
    _check_project(project_id)
    rows = [r for r in DEPLOYS[project_id] if r["environment"] == environment]
    if before:
        rows = [r for r in rows if r["created_at"] < before]
    return [dict(r) for r in rows[: max(1, min(limit or 20, 100))]]


def last_successful_deploy(project_id: int, environment: str, before: str) -> dict | None:
    for r in list_deployments(project_id, environment, before, 100):
        if r["status"] == "success":
            return r
    return None


def top_errors(minutes: int = 30, limit: int = 5) -> list[dict]:
    rows = [r for r in TOP if minutes >= 30 or r["error_started_at"] >= t("14:00")]
    return [dict(r) for r in rows[: max(1, limit or 5)]]


def http_errors_by_service(minutes: int = 30, status_class: str = "5xx", limit: int = 10) -> list[dict]:
    return [{"service": r["name"], "error_rate_pct": r["error_rate"],
             "errors": int(r["error_rate"] * 137), "started_at": r["error_started_at"],
             "top_status": 502 if r["name"] == "checkout" else 504 if r["name"] == "payment" else 500}
            for r in TOP[: limit or 10]]


def requests_by_version(service: str, at: str, canary: bool = False) -> list[dict]:
    if service == "payment":
        if canary and t("14:02") <= at < t("14:12"):
            return [{"sha": PAYMENT_NEW, "share": 0.10}, {"sha": PAYMENT_OLD, "share": 0.90}]
        sha = PAYMENT_NEW if t("14:02") <= at < t("14:12") else PAYMENT_OLD
        return [{"sha": sha, "share": 1.0}]
    known = {"checkout": CHECKOUT_OK, "cart": CART_OK}
    return [{"sha": known[service], "share": 1.0}] if service in known else []


def query_logs(service: str, start: str, end: str | None = None, contains: str | None = None,
               limit: int = 100) -> list[str]:
    if service == "payment":
        lines = [f"{t('14:0' + str(m))[:19]} ERROR payment-api: timeout after 5000ms calling psp-gateway "
                 f"(pool exhausted, active=200/200) build={PAYMENT_NEW}" for m in range(9, 6, -1)]
        lines.append(f"{t('14:05')[:19]} WARN payment-api: connection pool usage 180/200 build={PAYMENT_NEW}")
    elif service == "checkout":
        lines = [f"{t('14:08')[:19]} ERROR checkout-web: upstream payment returned 504, replying 502"] * 3
    else:
        lines = [f"{t('14:10')[:19]} INFO {service}: request handled"]
    if contains:
        lines = [x for x in lines if contains.lower() in x.lower()]
    return lines[: limit or 100]


def pod_events(service: str, since: str, namespace: str = "prod") -> list[dict]:
    if service == "payment":
        return [{"pod": "payment-7d9f-x2k", "reason": "Unhealthy", "message": "Readiness probe failed", "at": t("14:08")},
                {"pod": "payment-7d9f-x2k", "reason": "Restarted", "count": 2, "at": t("14:09")}]
    return []


def run_tool(name: str, args: dict, canary: bool = False):
    """Chạy một tool của thế giới giả (args đã qua validate). Tool không có dữ liệu thì trả rỗng."""
    a = dict(args)
    if name == "metrics.top_errors":
        return top_errors(a.get("minutes", 30), a.get("limit", 5))
    if name == "metrics.http_errors_by_service":
        return http_errors_by_service(a.get("minutes", 30), a.get("status_class", "5xx"), a.get("limit", 10))
    if name == "metrics.requests_by_version":
        return requests_by_version(a["service"], a["at"], canary)
    if name == "loki.query_logs":
        return query_logs(a["service"], a["start"], a.get("end"), a.get("contains"), a.get("limit", 100))
    if name == "gitlab.list_deployments":
        return list_deployments(a["project_id"], a["environment"], a.get("before"), a.get("limit", 20))
    if name == "gitlab.last_successful_deploy":
        return last_successful_deploy(a["project_id"], a["environment"], a["before"])
    if name == "gitlab.search_projects":
        q = a["query"].lower()
        return [{"id": pid, "path": f"shop/{svc}"} for svc, pid in PROJECTS.items() if q in svc]
    if name == "k8s.list_pod_events":
        return pod_events(a["service"], a["since"], a.get("namespace", "prod"))
    return {"items": [], "note": "Demo world: this tool exists but has no data in this lab."}


def ns(x):
    """dict/list -> SimpleNamespace để script viết được `deploy.sha` như ví dụ trong bài."""
    if isinstance(x, dict):
        return SimpleNamespace(**{k: ns(v) for k, v in x.items()})
    if isinstance(x, list):
        return [ns(v) for v in x]
    return x


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    names = list(CATALOG)
    chars = sum(len(json.dumps(as_function(n), ensure_ascii=False)) for n in names)
    print(f"Catalog: {len(names)} tool, {len(permitted())} được phép, {len(DENIED_TOOLS)} bị ẩn với user này")
    print(f"Ký tự định nghĩa đầy đủ: {chars:,} (~{chars // 4:,} token theo 4 ký tự/token)")
    for word in ("log", "error", "deployment"):
        hit = [n for n in names if word in n]
        print(f"  tên chứa '{word}': {len(hit)}")
    by = Counter(n.split('.')[0] for n in names)
    print("  theo integration:", ", ".join(f"{k} {v}" for k, v in sorted(by.items())))
