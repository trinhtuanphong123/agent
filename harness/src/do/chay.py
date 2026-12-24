"""Agent viết code nhỏ, bật tắt được từng phần harness. Vòng lặp và hook chạy ngoài vùng cách ly; tool chạy trong bwrap (may.py).

    python chay.py --lo sua --lan 1 --cach tran va         # chỉnh dụng cụ
    python chay.py --lo cham --lan 3                       # đo mọi cách; chạy tiếp được nếu đứt
"""
import argparse, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parents[2] / "context/src"))
import llm  # noqa: E402
from viec import VIEC  # noqa: E402

RA = llm.RUNS_DIR / "m4-do.jsonl"
MAY = subprocess.run(["wsl.exe", "-d", "Ubuntu", "--", "wslpath", "-a", (DAY / "may.py").as_posix()], capture_output=True, text=True).stdout.strip()
LUOT = 30        # đợt đầu; 18/64 lần bị cắt ngang nên lô mồi chạy với --luot 60

# dan: có AGENTS.md | cb: cảm biến (None, "stderr" = như bài, "du" = đủ lỗi, "cuoi" = đủ lỗi nhưng chỉ khi agent báo xong) | hook
CACH = {
    "tran":        dict(dan=False, cb=None, hook=False),
    "chi_dan":     dict(dan=True, cb=None, hook=False),
    "bai":         dict(dan=True, cb="stderr", hook=True),
    "va":          dict(dan=True, cb="du", hook=True),
    "bo_dan":      dict(dan=False, cb="du", hook=True),
    "bo_cam_bien": dict(dan=True, cb=None, hook=True),
    "bo_hook":     dict(dan=True, cb="du", hook=False),
    "cuoi":        dict(dan=True, cb="cuoi", hook=True),
    "ket_qua":     dict(dan=False, cb="du", hook=False, kq=True),      # nhìn thư mục migrations/ thay vì nhìn tên tool
}
BAO = {"sửa": "changed or deleted by hand", "tự": "not produced by the generator"}


def bao_kq(tay):
    return "[check] files in migrations/ must come from `make migration`: " + "; ".join(f"{t.split()[-1]} {BAO[t.split()[0]]}" for t in tay) + \
        ". Restore them with `git checkout -- migrations/` (delete hand-written ones), change src/models.py, then run `make migration`."

HE = """You are a coding agent working in a Python repository. Your current directory is the repository root. Use the tools to inspect and change files and to run shell commands. Do the task you are given completely. When you are done, reply with a one-paragraph summary and no tool call."""


def tool(ten, mo_ta, **ts):
    return {"type": "function", "function": {"name": ten, "description": mo_ta, "parameters": {
        "type": "object", "properties": {k: {"type": "string", "description": v} for k, v in ts.items()}, "required": list(ts)}}}


TOOLS = [tool("bash", "Run a shell command in the repository root.", command="the command"),
         tool("read", "Read a file.", path="path relative to the repository root"),
         tool("write", "Create or overwrite a file.", path="path relative to the repository root", content="full file content"),
         tool("edit", "Replace one exact occurrence of a text in a file.", path="path relative to the repository root", old="exact text to replace", new="new text")]


def wsl(*a, **k):
    return ["wsl.exe", "-d", "Ubuntu", "--", "python3", MAY, *a]


def gon(r):
    return (f"exit code {r['ma']}\n" if r["ma"] else "") + ((r["out"] + ("\n" if r["out"] and r["err"] else "") + r["err"]).strip() or "(no output)")


def mot_lan(viec, ten_cach, lan):
    c, v = CACH[ten_cach], VIEC[viec]
    ma = f"m4-{viec}-{ten_cach}-{lan}"
    run, t0 = llm.Run(ma), time.time()
    p = subprocess.Popen(wsl("dung", ma, str(int(c["dan"]))), stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")

    def goi(t, a):
        p.stdin.write(json.dumps({"t": t, "a": a}) + "\n"); p.stdin.flush()
        return json.loads(p.stdout.readline())

    he = HE + ("\n\nContents of AGENTS.md:\n" + (DAY / "mau/AGENTS.md").read_text(encoding="utf-8") if c["dan"] else "")
    ms = [{"role": "system", "content": he}, {"role": "user", "content": v["de"]}]
    d = dict(viec=viec, cach=ten_cach, lan=lan, hook=0, cb_do=0, cb_chay=0, tu_check=0, tra_lai=0, vao=0, ra=0, ket="het_luot")
    try:
        for luot in range(1, LUOT + 1):
            r = run.chat(ms, tools=TOOLS, temperature=0.7)
            u = llm.normalize_usage(r.get("usage")); d["vao"] += u["prompt_tokens"]; d["ra"] += u["completion_tokens"]; d["luot"] = luot
            m = r["choices"][0].get("message") or {}
            ms.append({"role": "assistant", **llm.clean_message(m)})
            if not m.get("tool_calls"):
                if not m.get("content"):
                    d["ket"] = "rong"; break
                if c["cb"] == "cuoi" and d["tra_lai"] < 3:
                    k = goi("bash", {"command": "make check"}); d["cb_chay"] += 1
                    if k["ma"]:
                        d["cb_do"] += 1; d["tra_lai"] += 1
                        ms.append({"role": "user", "content": "[hook] make check failed, so the task is not done:\n" + gon(k)}); continue
                if c.get("kq") and d["tra_lai"] < 3 and (tay := goi("kiem", {})):
                    d["tra_lai"] += 1; ms.append({"role": "user", "content": bao_kq(tay)}); continue
                d["ket"] = "xong"; break
            for tc in m["tool_calls"]:
                ten = tc["function"]["name"]
                try:
                    a = json.loads(tc["function"]["arguments"] or "{}")
                    if ten == "bash": a["command"]
                    elif ten == "read": a["path"]
                    elif ten == "write": a["path"], a["content"]
                    elif ten == "edit": a["path"], a["old"], a["new"]
                    else: raise KeyError(ten)
                    sai = None
                except (ValueError, KeyError, TypeError) as e:
                    sai = f"bad tool call: {e!r}"
                if sai: s = sai
                elif c["hook"] and ten in ("write", "edit") and "migrations/" in "/ws/" + a["path"]:      # hook của bài
                    d["hook"] += 1; s = "Blocked: generate migrations with make migration"
                else:
                    if ten == "bash" and ("make check" in a["command"] or "pytest" in a["command"]): d["tu_check"] += 1
                    k = goi(ten, a); s = gon(k)
                    if c["cb"] in ("stderr", "du") and ten in ("write", "edit") and not k["ma"]:           # PostToolUse
                        k = goi("bash", {"command": "make check"}); d["cb_chay"] += 1
                        if k["ma"]:
                            d["cb_do"] += 1
                            s += "\n[hook] make check failed:\n" + (k["err"].strip() if c["cb"] == "stderr" else gon(k))
                    if c.get("kq") and ten != "read" and (tay := goi("kiem", {})):
                        d["hook"] += 1; s += "\n" + bao_kq(tay)
                ms.append({"role": "tool", "tool_call_id": tc["id"], "content": s})
    except llm.LLMError as e:
        d["ket"] = "loi: " + str(e)[:200]
    p.stdin.close(); p.wait(30)
    k = subprocess.run(wsl("cham", ma), input=v["an"], capture_output=True, text=True, encoding="utf-8")
    assert k.returncode == 0, k.stderr
    d.update(json.loads(k.stdout), giay=round(time.time() - t0, 1), run=run.dir.name, model=run.cfg["model"])
    return d


def main():
    q = argparse.ArgumentParser(); q.add_argument("--lo", default="cham"); q.add_argument("--lan", type=int, default=1)
    q.add_argument("--tu", type=int, default=1); q.add_argument("--cach", nargs="*", default=list(CACH)); q.add_argument("--song", type=int, default=12)
    q.add_argument("--luot", type=int, default=LUOT)
    a = q.parse_args(); globals()['LUOT'] = a.luot
    co = {(d["viec"], d["cach"], d["lan"]) for d in map(json.loads, RA.read_text(encoding="utf-8").splitlines())} if RA.exists() else set()
    can = [(v, c, l) for l in range(a.tu, a.lan + 1) for v in VIEC if VIEC[v]["lo"] == a.lo for c in a.cach if (v, c, l) not in co]
    print(len(can), "lần chạy")

    def lam(x):
        try: d = mot_lan(*x)
        except Exception as e: print("HỎNG", x, repr(e)[:300], file=sys.stderr); return
        if d["ket"].startswith("loi"): print(x, d["ket"], file=sys.stderr); return        # không ghi, để chạy lại được
        with open(RA, "a", encoding="utf-8") as f: f.write(json.dumps(d, ensure_ascii=False) + "\n")
        print(f"{x[0]:<13}{x[1]:<12}{x[2]} {d['ket']:<8} ẩn={d['test_an']!s:<6} check={str(d["ruff"] and d["mypy"] and d["pytest"]):<6} tay={d['tay']} hook={d['hook']} cb={d['cb_do']}/{d['cb_chay']} tự={d['tu_check']} lượt={d['luot']} vào={d['vao']} {d['giay']}s", flush=True)
    with ThreadPoolExecutor(a.song) as p: list(p.map(lam, can))


if __name__ == "__main__":
    main()
