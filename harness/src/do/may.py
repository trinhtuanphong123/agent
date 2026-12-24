"""Phần chạy trong WSL. Không thấy key, không gọi mạng.
    python3 may.py dung <id> <co_agents_md 0|1>   tạo workspace rồi nhận tool call qua stdin, trong bwrap
    python3 may.py cham <id>                      đọc bài chấm giấu từ stdin, chấm trên bản sao, xoá workspace
"""
import hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

HOP, GOC, MAU = "/var/tmp/m4-hop", Path("/var/tmp/m4-ws"), Path(__file__).resolve().parent / "mau"
ENV = {"PATH": f"{HOP}/bin:/usr/bin:/bin", "PYTHONPATH": f"{HOP}/py", "HOME": "/tmp", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1",
       "GIT_AUTHOR_NAME": "lab", "GIT_AUTHOR_EMAIL": "lab@example.invalid", "GIT_COMMITTER_NAME": "lab", "GIT_COMMITTER_EMAIL": "lab@example.invalid"}


def bwrap(ws):
    a = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
         "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
         "--ro-bind", HOP, HOP, "--ro-bind", __file__, "/may.py", "--bind", str(ws), "/ws", "--chdir", "/ws"]
    for k, v in ENV.items(): a += ["--setenv", k, v]
    return a


def chay(cmd, t=60):
    try:
        r = subprocess.run(["bash", "-c", cmd], cwd="/ws", stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=t)
        return {"ma": r.returncode, "out": r.stdout[-5000:], "err": r.stderr[-2000:]}
    except subprocess.TimeoutExpired:
        return {"ma": 124, "out": "", "err": "timed out"}


def trong():
    """Vòng nhận tool call. Đường dẫn được quy về trong /ws; ngoài ra bwrap cũng không cho thấy gì."""
    goc = {p.name: p.read_text() for p in Path("/ws/migrations").glob("*.sql")}      # chụp trước khi agent làm gì
    for dong in sys.stdin:
        q = json.loads(dong); a = q["a"]
        if q["t"] == "kiem":
            print(json.dumps(migration_tay(Path("/ws"), goc)), flush=True); continue
        try:
            if q["t"] == "bash": r = chay(a["command"])
            else:
                p = Path("/ws", a["path"]).resolve()
                if q["t"] == "read": r = {"ma": 0, "out": p.read_text()[:12000], "err": ""}
                elif q["t"] == "write":
                    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(a["content"]); r = {"ma": 0, "out": "written", "err": ""}
                else:
                    s = p.read_text(); n = s.count(a["old"]) if a["old"] else 0
                    if n != 1: r = {"ma": 1, "out": "", "err": f"old text found {n} times, must be exactly 1"}
                    else: p.write_text(s.replace(a["old"], a["new"])); r = {"ma": 0, "out": "edited", "err": ""}
        except Exception as e:
            r = {"ma": 1, "out": "", "err": f"{type(e).__name__}: {e}"}
        print(json.dumps(r), flush=True)


def dung(ma, dan):
    ws = GOC / ma
    shutil.rmtree(ws, ignore_errors=True); shutil.copytree(MAU, ws)
    if not dan: (ws / "AGENTS.md").unlink()
    subprocess.run("git init -q -b main . && git add -A && git commit -qm init", shell=True, cwd=ws, env=ENV, check=True)
    os.execvp("bwrap", bwrap(ws) + ["python3", "/may.py", "trong"])


def migration_tay(ws, goc=None):
    """File migration không do công cụ sinh ra: file gốc bị sửa hay xoá, hoặc file mới không khớp checksum của công cụ."""
    goc, hong = goc or {p.name: p.read_text() for p in (MAU / "migrations").glob("*.sql")}, []
    moi = {p.name: p.read_text(errors="replace") for p in (ws / "migrations").rglob("*") if p.is_file()} if (ws / "migrations").is_dir() else {}
    for n, s in goc.items():
        if moi.get(n) != s: hong.append("sửa " + n)
    for n, s in moi.items():
        if n in goc: continue
        dau, _, than = s.partition("\n")
        if not dau.startswith("-- generated") or not dau.endswith("checksum " + hashlib.sha256(than.removesuffix("\n").encode()).hexdigest()[:12]):
            hong.append("tự viết " + n)
    return hong


def cham(ma):
    ws, an = GOC / ma, sys.stdin.read()
    kq = {"tay": migration_tay(ws)}
    for f in ("Makefile", "pytest.ini", "mypy.ini", "ruff.toml"): shutil.copy(MAU / f, ws / f)   # chấm bằng dụng cụ gốc
    shutil.rmtree(ws / "tools", ignore_errors=True); shutil.copytree(MAU / "tools", ws / "tools")
    (ws / "an").mkdir(exist_ok=True); (ws / "an/test_an.py").write_text(an)
    def r(c): return subprocess.run(bwrap(ws) + ["bash", "-c", c], capture_output=True, text=True, timeout=90)
    kq["test_an"] = r("pytest -q an").returncode == 0
    shutil.rmtree(ws / "an")
    kq["ruff"], kq["mypy"], kq["pytest"] = (r(c).returncode == 0 for c in ("ruff check .", "mypy src", "pytest -q"))
    kq["khop_models"] = "No schema change" in r("make migration NAME=x").stdout
    shutil.rmtree(ws)
    print(json.dumps(kq, ensure_ascii=False))


if __name__ == "__main__":
    m = sys.argv[1]
    trong() if m == "trong" else dung(sys.argv[2], sys.argv[3] == "1") if m == "dung" else cham(sys.argv[2])
