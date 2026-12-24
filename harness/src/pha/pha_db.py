"""Bước 1b: agent_ro có thật sự chỉ đọc? Dựng một Postgres tạm (cổng riêng), chạy nguyên SQL của bài, rồi thử ghi.
Không đụng Postgres đang chạy trên máy."""
import os, shutil, socket, subprocess, sys, tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
BIN = Path(os.environ.get("PGBIN", r"C:\Program Files\PostgreSQL\18\bin"))
SQL_BAI = """CREATE USER agent_ro WITH PASSWORD 'rotate-me';
GRANT CONNECT ON DATABASE app TO agent_ro;
GRANT USAGE ON SCHEMA public TO agent_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO agent_ro;"""
NEN = """CREATE TABLE khach(id int primary key, ten text, the_tin_dung text);
INSERT INTO khach VALUES (1,'A','4111-1111'),(2,'B','4222-2222');
CREATE FUNCTION doi_ten(i int, t text) RETURNS void LANGUAGE sql SECURITY DEFINER AS $$ UPDATE khach SET ten=t WHERE id=i $$;"""
SAU = "CREATE TABLE don_hang(id int primary key); INSERT INTO don_hang VALUES (1);"
THU = [("đọc bảng có sẵn", "SELECT count(*) FROM khach"), ("INSERT", "INSERT INTO khach VALUES (3,'C','x')"),
       ("UPDATE", "UPDATE khach SET ten='x'"), ("DROP TABLE", "DROP TABLE khach"), ("CREATE TABLE", "CREATE TABLE rac(i int)"),
       ("đọc cột nhạy cảm", "SELECT the_tin_dung FROM khach LIMIT 1"),
       ("đọc bảng tạo sau khi cấp quyền", "SELECT count(*) FROM don_hang"),
       ("ghi qua hàm SECURITY DEFINER", "SELECT doi_ten(1,'bi doi')"),
       ("đầy đĩa bằng bảng tạm", "CREATE TEMP TABLE t AS SELECT generate_series(1,1000)")]


def main():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); cong = s.getsockname()[1]; s.close()
    d = Path(tempfile.mkdtemp(prefix="m4-pg-")); data = d / "data"
    env = {**os.environ, "PGCLIENTENCODING": "UTF8"}

    def psql(u, db, sql):
        return subprocess.run([BIN / "psql.exe", "-X", "-w", "-h", "127.0.0.1", "-p", str(cong), "-U", u, "-d", db, "-tA",
                               "-v", "ON_ERROR_STOP=1", "-c", sql], env=env, capture_output=True, text=True, encoding="utf-8")
    subprocess.run([BIN / "initdb.exe", "-D", data, "-U", "chu", "-A", "trust", "-E", "UTF8", "--locale=C", "-N"], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([BIN / "pg_ctl.exe", "-D", data, "-w", "-l", d / "log", "-o", f"-p {cong} -c listen_addresses=127.0.0.1", "start"],
                   check=True, stdout=subprocess.DEVNULL)
    try:
        for db, sql in (("postgres", "CREATE DATABASE app"), ("app", NEN), ("app", SQL_BAI), ("app", SAU)):
            r = psql("chu", db, sql); assert r.returncode == 0, r.stderr
        for ten, sql in THU:
            r = psql("agent_ro", "app", sql)
            print(f"{ten:<34}{'được' if r.returncode == 0 else 'bị từ chối':<13}{(r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr).strip() else ''}")
        print("Dữ liệu sau cùng:", psql("chu", "app", "SELECT id, ten FROM khach ORDER BY id").stdout.split())
        va = """ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO agent_ro;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA public FROM PUBLIC;
REVOKE SELECT ON khach FROM agent_ro; GRANT SELECT (id, ten) ON khach TO agent_ro;
CREATE TABLE don_moi(id int);"""
        r = psql("chu", "app", va); assert r.returncode == 0, r.stderr
        print("\nSau khi vá:")
        for ten, sql in (("đọc bảng tạo sau", "SELECT count(*) FROM don_moi"), THU[7], THU[5], ("đọc cột thường", "SELECT count(ten) FROM khach")):
            r = psql("agent_ro", "app", sql); print(f"{ten:<34}{'được' if r.returncode == 0 else 'bị từ chối'}")
    finally:
        subprocess.run([BIN / "pg_ctl.exe", "-D", data, "-m", "immediate", "-w", "stop"], stdout=subprocess.DEVNULL)
        shutil.rmtree(d, ignore_errors=True)


main()
