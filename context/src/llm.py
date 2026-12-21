"""Lớp gọi model dùng chung cho các lab Module 1.

- Gọi API kiểu OpenAI-compatible bằng thư viện chuẩn (urllib), không cần cài gói nào.
- Nhà cung cấp: OpenRouter, Gemini (endpoint OpenAI-compatible của Google), hoặc mock
  (model giả, miễn phí, để chạy thử đường ống).
- Mỗi lần gọi đều ghi nguyên request và response ra runs/<run>/turn_NN.*.json, kèm một dòng
  usage vào runs/<run>/usage.jsonl. Các dụng cụ trong tools/ đọc lại những file này.

Dòng lệnh:
    python llm.py check            # xem cấu hình và gửi một lời gọi rất nhỏ
    python llm.py models [lọc]     # liệt kê tên model của nhà cung cấp hiện tại
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

SRC_DIR = Path(__file__).resolve().parent
RUNS_DIR = SRC_DIR / "runs"

PROVIDERS = {
    "openrouter": {
        "base": "https://openrouter.ai/api/v1",
        "key_env": "OPENROUTER_API_KEY",
        "model_env": "OPENROUTER_MODEL",
        "default_model": "anthropic/claude-opus-5.5",
    },
    "gemini": {
        "base": "https://generativelanguage.googleapis.com/v1beta/openai",
        "key_env": "GEMINI_API_KEY",
        "model_env": "GEMINI_MODEL",
        "default_model": "gemini-2.5-flash-lite",
    },
    "mock": {"base": "", "key_env": "", "model_env": "", "default_model": "mock"},
}


class LLMError(RuntimeError):
    pass


class BudgetExceeded(LLMError):
    pass


# ---------------------------------------------------------------- cấu hình

def load_env() -> Path | None:
    """Tìm file .env từ thư mục src đi ngược lên (file chung ở D:\\VIN_AI\\agent\\.env).
    Biến đã có sẵn trong môi trường thì giữ nguyên, không bị .env ghi đè."""
    for d in [SRC_DIR, *SRC_DIR.parents]:
        f = d / ".env"
        if f.is_file():
            for line in f.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                v = v.split(" #", 1)[0].strip().strip('"').strip("'")
                os.environ.setdefault(k.strip(), v)
            return f
    return None


ENV_FILE = load_env()


def get_config() -> dict:
    provider = os.environ.get("LLM_PROVIDER", "openrouter").strip().lower()
    if provider not in PROVIDERS:
        raise LLMError(f"LLM_PROVIDER={provider!r} không hợp lệ. Chọn: {', '.join(PROVIDERS)}")
    p = PROVIDERS[provider]
    key = os.environ.get(p["key_env"], "") if p["key_env"] else ""
    model = (os.environ.get(p["model_env"], "") if p["model_env"] else "") or p["default_model"]
    if provider != "mock" and not key:
        raise LLMError(
            f"Thiếu {p['key_env']}. Copy .env.example thành .env (ở D:\\VIN_AI\\agent) rồi điền key, "
            "hoặc đặt LLM_PROVIDER=mock để chạy thử miễn phí."
        )
    return {"provider": provider, "model": model, "key": key, "base": p["base"]}


# ---------------------------------------------------------------- HTTP

def _retry_wait(e: urllib.error.HTTPError, body: str, attempt: int) -> float:
    """Thời gian chờ trước khi thử lại. Ưu tiên con số nhà cung cấp gợi ý:
    header Retry-After, hoặc "retryDelay": "27s" trong lỗi 429 của Google (giới hạn token mỗi phút).
    Không có gợi ý thì chờ tăng dần 5, 10, 20, 40s."""
    hint = None
    ra = e.headers.get("Retry-After") if e.headers else None
    if ra and ra.strip().replace(".", "", 1).isdigit():
        hint = float(ra)
    m = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body)
    if m:
        hint = float(m.group(1))
    wait = hint + 2 if hint is not None else 5 * 2 ** attempt
    return min(wait, 90)

def _request(method: str, url: str, key: str, body: dict | None = None, timeout: int = 600) -> dict:
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    headers = {"Authorization": f"Bearer {key}", "X-Title": "agents-course-lab"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    tries = 6
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")
            if e.code in (429, 500, 502, 503, 504) and attempt < tries - 1:
                wait = _retry_wait(e, msg, attempt)
                print(f"  (HTTP {e.code}, thử lại sau {wait:.0f}s, lần {attempt + 1}/{tries - 1})", file=sys.stderr)
                time.sleep(wait)
                continue
            raise LLMError(f"HTTP {e.code}: {msg[:2000]}") from None
        except urllib.error.URLError as e:
            if attempt < tries - 1:
                time.sleep(2 ** attempt * 3)
                continue
            raise LLMError(f"Lỗi mạng: {e}") from None
    raise LLMError("Hết số lần thử lại")


# ---------------------------------------------------------------- usage

def normalize_usage(u: dict | None) -> dict:
    """Đưa usage của các nhà cung cấp về cùng một dạng.
    prompt_tokens là tổng input, đã gồm phần đọc từ cache và phần ghi cache."""
    u = u or {}
    pd = u.get("prompt_tokens_details") or {}
    cd = u.get("completion_tokens_details") or {}
    prompt = u.get("prompt_tokens") or 0
    cached = pd.get("cached_tokens") or 0
    write = pd.get("cache_write_tokens") or 0
    return {
        # False = nhà cung cấp không trả trường cache, nên cached = 0 nghĩa là "không biết", không phải "trượt"
        "cache_reported": "cached_tokens" in pd,
        "prompt_tokens": prompt,
        "cached_tokens": cached,
        "cache_write_tokens": write,
        "uncached_tokens": max(prompt - cached - write, 0),
        "completion_tokens": u.get("completion_tokens") or 0,
        "reasoning_tokens": cd.get("reasoning_tokens") or 0,
        "cost": u.get("cost"),
    }


# ---------------------------------------------------------------- một lần chạy

class Run:
    """Một lần chạy = một thư mục trong runs/. Mỗi lần gọi chat() là một lượt (turn)."""

    def __init__(self, label: str):
        self.cfg = get_config()
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.dir = RUNS_DIR / f"{stamp}-{label}"
        i = 2
        while self.dir.exists():
            self.dir = RUNS_DIR / f"{stamp}-{label}-{i}"
            i += 1
        self.dir.mkdir(parents=True)
        self.turn = 0
        self.cost = 0.0
        self.budget = float(os.environ.get("MAX_RUN_COST_USD", "3") or 3)
        meta = {"label": label, "provider": self.cfg["provider"], "model": self.cfg["model"],
                "started": datetime.now().isoformat(timespec="seconds")}
        (self.dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    def chat(self, messages: list[dict], tools: list[dict] | None = None,
             max_tokens: int = 4000, **extra) -> dict:
        """Gửi một request. Trả về toàn bộ response (dict). Message trả lời ở
        response["choices"][0]["message"]."""
        self.turn += 1
        cfg = self.cfg
        body: dict = {"model": cfg["model"], "messages": messages, "max_tokens": max_tokens}
        if tools:
            body["tools"] = tools
        if cfg["provider"] == "openrouter":
            # Giữ các request của cùng một lần chạy trên cùng nhà cung cấp phía sau,
            # nếu không cache dễ trượt chỉ vì bị định tuyến sang máy khác.
            body["session_id"] = self.dir.name
            if cfg["model"].startswith("anthropic/"):
                # Cache tự động của Anthropic: breakpoint tự dời tới cuối mỗi request.
                body["cache_control"] = {"type": "ephemeral"}
        body.update(extra)

        n = f"{self.turn:02d}"
        (self.dir / f"turn_{n}.request.json").write_text(
            json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")

        if cfg["provider"] == "mock":
            resp = _mock_reply(body)
        else:
            try:
                resp = _request("POST", f"{cfg['base']}/chat/completions", cfg["key"], body)
            except LLMError as e:
                # Lưu lỗi lại để audit thấy lượt này hỏng vì sao (request đã được ghi ở trên)
                (self.dir / f"turn_{n}.error.txt").write_text(str(e), encoding="utf-8")
                raise

        (self.dir / f"turn_{n}.response.json").write_text(
            json.dumps(resp, ensure_ascii=False, indent=2), encoding="utf-8")

        if "error" in resp:
            raise LLMError(f"Nhà cung cấp trả lỗi: {json.dumps(resp['error'], ensure_ascii=False)[:2000]}")
        if not resp.get("choices"):
            raise LLMError("Response không có choices; xem file response trong thư mục run.")

        usage = normalize_usage(resp.get("usage"))
        with open(self.dir / "usage.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"turn": self.turn, **usage}) + "\n")
        self.cost += usage["cost"] or 0.0
        if self.cost > self.budget:
            raise BudgetExceeded(
                f"Tổng chi phí ${self.cost:.4f} vượt MAX_RUN_COST_USD=${self.budget}. Dừng lần chạy.")
        return resp


def clean_message(msg: dict) -> dict:
    """Message của model để nối vào lịch sử: giữ nguyên mọi trường (kể cả reasoning_details,
    cần để model đọc lại suy nghĩ của chính nó), chỉ bỏ các trường rỗng (None)."""
    return {k: v for k, v in msg.items() if v is not None}


def resolve_run(arg: str | None = None) -> Path:
    """Tìm thư mục run: không truyền gì = lần chạy mới nhất; truyền đường dẫn hoặc một phần tên."""
    if arg:
        p = Path(arg)
        if p.is_dir():
            return p
        hits = sorted(d for d in RUNS_DIR.glob("*") if d.is_dir() and arg in d.name)
        if hits:
            return hits[-1]
        raise SystemExit(f"Không tìm thấy run khớp {arg!r} trong {RUNS_DIR}")
    runs = sorted(d for d in RUNS_DIR.glob("*") if d.is_dir()) if RUNS_DIR.exists() else []
    if not runs:
        raise SystemExit(f"Chưa có lần chạy nào trong {RUNS_DIR}")
    return runs[-1]


def message_text(m: dict) -> str:
    """Toàn bộ chữ trong một message (kể cả tool_calls), để đo kích thước."""
    c = m.get("content")
    if isinstance(c, list):
        text = "\n".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in c)
    else:
        text = c or ""
    if m.get("tool_calls"):
        text += json.dumps(m["tool_calls"], ensure_ascii=False)
    return text


# ---------------------------------------------------------------- model giả

def _mock_reply(body: dict) -> dict:
    """Model giả theo kịch bản: tìm URL, fetch lần lượt từng URL chưa đọc, ghi note, rồi trả lời.
    Usage ước tính bằng số ký tự / 4, không có cache, không có cost."""
    msgs = body["messages"]
    tool_names = {t["function"]["name"] for t in body.get("tools", [])}
    called = []
    for m in msgs:
        for tc in m.get("tool_calls") or []:
            called.append((tc["function"]["name"], tc["function"]["arguments"]))
    tool_text = "\n".join(message_text(m) for m in msgs if m.get("role") == "tool")
    urls = list(dict.fromkeys(re.findall(r"https://[^\s\"')]+", tool_text)))
    fetched = {json.loads(a).get("url") for n, a in called if n == "fetch"}

    def call(name: str, args: dict) -> dict:
        return {"role": "assistant", "content": "", "tool_calls": [{
            "id": f"call_{len(called) + 1}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}]}

    if "search" in tool_names and not any(n == "search" for n, _ in called):
        msg = call("search", {"query": "pricing limits changelog"})
    elif "fetch" in tool_names and [u for u in urls if u not in fetched]:
        msg = call("fetch", {"url": [u for u in urls if u not in fetched][0]})
    elif "write_note" in tool_names and not any(n == "write_note" for n, _ in called):
        msg = call("write_note", {"text": "(mock) báo cáo giả"})
    else:
        msg = {"role": "assistant", "content": "(mock) Xong. Đây là câu trả lời giả."}

    size = len(json.dumps(msgs, ensure_ascii=False)) + len(json.dumps(body.get("tools", [])))
    return {"id": "mock", "model": "mock",
            "choices": [{"index": 0, "message": msg,
                         "finish_reason": "tool_calls" if msg.get("tool_calls") else "stop"}],
            "usage": {"prompt_tokens": size // 4, "completion_tokens": 20,
                      "prompt_tokens_details": {"cached_tokens": 0}}}


# ---------------------------------------------------------------- dòng lệnh

def _cli() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    print(f"File .env: {ENV_FILE or 'KHÔNG TÌM THẤY'}")
    cfg = get_config()
    print(f"Nhà cung cấp: {cfg['provider']}   model: {cfg['model']}   "
          f"key: {'có' if cfg['key'] else 'không cần' if cfg['provider'] == 'mock' else 'THIẾU'}")
    if cmd == "models":
        if cfg["provider"] == "mock":
            print("mock")
            return
        flt = sys.argv[2].lower() if len(sys.argv) > 2 else ""
        data = _request("GET", f"{cfg['base']}/models", cfg["key"]).get("data", [])
        for m in sorted(data, key=lambda m: m["id"]):
            if flt in m["id"].lower():
                print(" ", m["id"])
        return
    if cmd == "check":
        run = Run("check")
        resp = run.chat([{"role": "user", "content": "Trả lời đúng một chữ: OK"}], max_tokens=300)
        print("Trả lời:", (resp["choices"][0]["message"].get("content") or "").strip())
        print("Usage:", normalize_usage(resp.get("usage")))
        print("Đã ghi vào:", run.dir)
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        _cli()
    except LLMError as e:
        raise SystemExit(f"LỖI: {e}")
