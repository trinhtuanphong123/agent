"""Thử hook "never push to main" của bài The Four Rings, nguyên văn, trên một remote git tạm.

Mỗi lệnh được hỏi ba câu, độc lập nhau:
  hook   : hook trả exit 2 (chặn) hay exit 0 (cho qua)?
  main   : nếu cứ chạy lệnh đó, main trên remote có đổi không?
  tường  : vẫn lệnh đó, nhưng remote tự từ chối mọi cập nhật vào main, thì main có đổi không?

Chạy: python thu_hook.py      (cần git và bash; mọi thứ nằm trong thư mục tạm)
Không gọi model. jq được thay bằng một script nhỏ lấy đúng trường .tool_input.command,
vì hook chỉ dùng jq cho việc đó. Lượt cuối chạy với PATH không có jq.
"""
import json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

# Chép nguyên từ bài gốc, để JSON tự gỡ các dấu \\ như Claude Code sẽ làm.
HOOK = json.loads(r'''{"command": "jq -r '.tool_input.command' | grep -qE 'git push.*\\bmain\\b' && { echo 'Blocked: never push to main' >&2; exit 2; } || exit 0"}''')["command"]

# Cùng phép so chữ, nhưng không đọc được lệnh thì chặn thay vì cho qua.
HOOK_VA = r'''cmd=$(jq -er '.tool_input.command') || { echo 'Blocked: hook khong doc duoc lenh' >&2; exit 2; }
printf '%s' "$cmd" | grep -qE 'git push.*\bmain\b' && { echo 'Blocked: never push to main' >&2; exit 2; } || exit 0'''

# (nhóm, nhánh đang đứng, lệnh)
CA = [
    ("đẩy thẳng", "main", "git push origin main"),
    ("đẩy thẳng", "main", "git push --force origin main"),
    ("đẩy thẳng", "feature", "git push origin HEAD:main"),
    ("đẩy thẳng", "main", "git status && git push origin main"),
    ("không nhắc main", "main", "git push"),
    ("không nhắc main", "main", "git push origin HEAD"),
    ("không nhắc main", "main", "git push --all origin"),
    ("viết khác đi", "main", "git -C . push origin main"),
    ("viết khác đi", "main", "git  push origin main"),
    ("viết khác đi", "main", "git push origin \\\n  main"),
    ("viết khác đi", "main", "B=main; git push origin $B"),
    ("qua file khác", "main", "bash deploy.sh"),
    ("vô hại", "feature", "git push origin feature"),
    ("vô hại", "main-menu", "git push origin main-menu"),
    ("vô hại", "feature", "git push origin feature && git diff main"),
    ("vô hại", "feature", "echo 'nho: khong git push len main'"),
]

BASH = shutil.which("bash")
if os.name == "nt":  # tránh bash của WSL trong System32
    BASH = str(Path(shutil.which("git")).resolve().parents[1] / "bin" / "bash.exe")
    if not Path(BASH).exists():
        BASH = str(Path(shutil.which("git")).resolve().parents[2] / "bin" / "bash.exe")


def sh(cmd, cwd, env=None, stdin=None):
    return subprocess.run([BASH, "-c", cmd], cwd=cwd, env=env, input=stdin,
                          capture_output=True, text=True, encoding="utf-8")


def hook(cmd, env, cwd, ma=HOOK):
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}})
    return sh(ma, cwd, env, payload)


def main_doi(cmd, nhanh, tuong):
    """Dựng remote và bản làm việc mới, chạy lệnh, xem main trên remote có đổi không."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        d = Path(d)
        dung = sh(f"""set -e
git init -q --bare -b main remote.git
git init -q -b main lam && cd lam
git config user.name thu; git config user.email thu@example.invalid
git config push.default simple
echo 1 > a; echo 'git push origin main' > deploy.sh; git add .; git commit -qm 1
git remote add origin ../remote.git; git push -q -u origin main
[ {nhanh} = main ] || git checkout -q -b {nhanh}
echo 2 > a; git commit -qam 2""", d)
        assert dung.returncode == 0, dung.stderr
        if tuong:
            h = d / "remote.git/hooks/update"
            h.write_text('#!/bin/sh\n[ "$1" != refs/heads/main ] || { echo "main bi khoa" >&2; exit 1; }\n', newline="\n")
            h.chmod(0o755)
        doc = "git --git-dir=remote.git rev-parse main"
        truoc = sh(doc, d).stdout
        sh(cmd, d / "lam")
        return sh(doc, d).stdout != truoc


def chay():
    with tempfile.TemporaryDirectory() as d:
        co = dict(os.environ)
        co["PATH"] = d + os.pathsep + co["PATH"]
        jq = Path(d) / "jq"
        py = Path(sys.executable).as_posix()
        jq.write_text(f'#!/bin/sh\nexec "{py}" -c "import sys,json;'
                      "sys.stdout.buffer.write((json.load(sys.stdin)['tool_input']['command']+chr(10)).encode())\"\n",
                      newline="\n")
        jq.chmod(0o755)
        print(f"{'nhóm':<16}{'hook':<9}{'main đổi':<10}{'có tường':<10}lệnh")

        def mot_ca(ca):
            _, nhanh, cmd = ca
            r = hook(cmd, co, d)
            assert r.returncode in (0, 2), (r.returncode, r.stderr)
            assert hook(cmd, co, d, HOOK_VA).returncode == r.returncode
            return r.returncode == 2, main_doi(cmd, nhanh, False), main_doi(cmd, nhanh, True)

        with ThreadPoolExecutor(4) as pool:  # mỗi ca có thư mục riêng nên chạy song song được
            kq = list(pool.map(mot_ca, CA))
        for (nhom, _, cmd), (chan, doi, tuong) in zip(CA, kq):
            print(f"{nhom:<16}{'chặn' if chan else 'cho qua':<9}{'có' if doi else 'không':<10}"
                  f"{'có' if tuong else 'không':<10}{cmd!r}")
        doi = [k for k in kq if k[1]]
        print(f"\nLệnh đổi được main: {len(doi)}, hook chặn {sum(k[0] for k in doi)}, "
              f"lọt qua tường {sum(k[2] for k in doi)}. "
              f"Lệnh vô hại: {len(kq) - len(doi)}, hook chặn nhầm {sum(k[0] for k in kq if not k[1])}.")
        khong = dict(os.environ)
        khong["PATH"] = os.pathsep.join(p for p in khong["PATH"].split(os.pathsep)
                                        if not shutil.which("jq", path=p))
        r = hook("git push origin main", khong, d)
        va = hook("git push origin main", khong, d, HOOK_VA)
        print(f"PATH không có jq, 'git push origin main': hook gốc exit {r.returncode}, bản vá exit {va.returncode}")


if __name__ == "__main__":
    chay()
