#!/bin/bash
# Dựng hộp công cụ cho lab trong /var/tmp của WSL (/tmp mất khi WSL tắt): make, ruff, mypy, pytest. Không cài gì vào hệ thống.
# Chạy từ Git Bash:  MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu -- bash /mnt/d/VIN_AI/agent/harness/src/cai/hop_cong_cu.sh
set -e
cd /
D=/var/tmp/m4-hop
[ -f $D/xong ] && { echo "đã có $D"; exit 0; }
rm -rf $D && mkdir -p $D/bin $D/py $D/tai && cd $D/tai
apt-get download make >/dev/null 2>&1 && dpkg -x make_*.deb deb && cp deb/usr/bin/make $D/bin/
python3 - <<'P'
# Không có pip trong Ubuntu này: lấy wheel từ PyPI bằng thư viện chuẩn, kiểm sha256, rồi giải nén.
import hashlib, io, json, re, sys, urllib.request, zipfile
goi = {"ruff": "0.16.3", "mypy": "2.3.0", "pytest": "9.1.1", "pluggy": None, "iniconfig": None, "packaging": None,
       "pygments": None, "mypy_extensions": None, "typing_extensions": None, "pathspec": None, "librt": None, "ast_serialize": None}
v = f"cp{sys.version_info[0]}{sys.version_info[1]}"
for ten, ban in goi.items():
    u = f"https://pypi.org/pypi/{ten}/" + (f"{ban}/json" if ban else "json")
    f = json.load(urllib.request.urlopen(u, timeout=60))["urls"]
    def diem(x):
        n = x["filename"]
        if not n.endswith(".whl"): return 0
        if n.endswith("none-any.whl"): return 1
        if "manylinux" in n and "x86_64" in n and (f"{v}-{v}-" in n or "py3-none" in n or "abi3" in n): return 2
        return 0
    x = max(f, key=diem)
    if not diem(x): print("không có wheel cho", ten); continue
    b = urllib.request.urlopen(x["url"], timeout=120).read()
    assert hashlib.sha256(b).hexdigest() == x["digests"]["sha256"]
    zipfile.ZipFile(io.BytesIO(b)).extractall("/var/tmp/m4-hop/py")
    print(x["filename"])
P
cp $D/py/ruff-*.data/scripts/ruff $D/bin/ && chmod +x $D/bin/*
for t in mypy pytest; do printf '#!/bin/sh\nexec python3 -m %s "$@"\n' $t > $D/bin/$t; chmod +x $D/bin/$t; done
rm -rf $D/tai
export PATH=$D/bin:$PATH PYTHONPATH=$D/py
make --version | head -1; ruff --version; mypy --version; pytest --version
touch $D/xong
