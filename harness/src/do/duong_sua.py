"""Agent sửa file bằng tool edit/write hay bằng bash? Đọc lại log của các lần chạy ($0)."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "context/src"))
import llm
GHI = re.compile(r"sed\s+(-\w+\s+)*-i|(?<![0-9&>])>{1,2}\s*(?!/dev/null|&)[\w./]+|\btee\b|write_text|open\([^)]*['\"][wa]\+?['\"]|\bgit (checkout|restore|apply|stash)\b|\b(mv|cp|rm|patch)\s")


def goi(ten_run):
    """Mọi tool call của một lần chạy, theo thứ tự."""
    for f in sorted((llm.RUNS_DIR / ten_run).glob("turn_*.response.json"), key=lambda p: int(p.name.split("_")[1].split(".")[0])):
        for tc in (json.loads(f.read_text(encoding="utf-8"))["choices"][0].get("message") or {}).get("tool_calls") or []:
            try: yield tc["function"]["name"], json.loads(tc["function"]["arguments"] or "{}")
            except ValueError: pass


def ghi_bash(a):
    return bool(GHI.search(a.get("command", "")))


if __name__ == "__main__":
    ds = [json.loads(l) for l in (llm.RUNS_DIR / "m4-do.jsonl").read_text(encoding="utf-8").splitlines()]
    ds = [d for d in ds if not d["viec"].startswith("s_")]
    tool = bash = mig = lan_bash = 0
    for d in ds:
        t = b = 0
        for n, a in goi(d["run"]):
            if n in ("edit", "write"): t += 1
            elif n == "bash" and ghi_bash(a):
                b += 1
                if "migrations/" in a["command"] and not re.search(r"make migration", a["command"]): mig += 1; print("  chạm migrations:", d["viec"], d["cach"], d["lan"], repr(a["command"][:230]))
        tool += t; bash += b; lan_bash += b > 0
    print(f"{len(ds)} lần chạy: {tool} lần sửa bằng edit/write, {bash} lệnh bash có ghi file, ở {lan_bash} lần chạy")
