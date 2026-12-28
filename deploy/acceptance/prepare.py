"""只准备本地 Docker 验收用白名单构建目录、随机凭据和本地 TLS。"""
import hashlib
import json
from pathlib import Path
import secrets
import shutil
import subprocess

root = Path(__file__).resolve().parents[2]
out = root / "output/environment-20261228"
private = out / "private"
lab = out / "lab"
for folder in (private, lab):
    folder.mkdir(parents=True, exist_ok=True)
    assert folder.resolve() == folder
backend = lab / "backend"
allowed = set()
for file in [root/"backend/Dockerfile", root/"backend/requirements.txt",
             root/"backend/tools/private_snapshot.py", *(root/"backend/app").rglob("*")]:
    if not file.is_file() or (file.name != "Dockerfile" and file.suffix not in
                              {".py", ".js", ".css", ".html", ".json", ".txt"}):
        continue
    assert file.resolve() == file
    dest = lab / file.relative_to(root)
    allowed.add(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(file, dest)
for f in backend.rglob("*"):
    if f.is_file():
        assert f in allowed and f.resolve() == f
        assert (root/f.relative_to(lab)).read_bytes() == f.read_bytes()
        assert f.name != ".env" and "data" != f.relative_to(backend).parts[0]
shutil.copyfile(root/"deploy/postgres_schema.sql",lab/"schema.sql")
if not (private/"credentials.json").exists():
    creds = {k:secrets.token_hex(32) for k in ("pg","ops","app","admin","owner")}
    (private/"credentials.json").write_text(json.dumps(creds))
creds = json.loads((private/"credentials.json").read_text())
salt = hashlib.sha256(creds["app"].encode()).hexdigest()[:32]
value = hashlib.scrypt(creds["ops"].encode(),salt=salt.encode(),n=16384,r=8,p=1).hex()
account = json.dumps({"test_operator":f"scrypt${salt}${value}"})
(private/"compose.env").write_text("PG_TEST="+creds["pg"]+"\n")
(private/"api.env").write_text(f"""APP_SECRET={creds['app']}
OPS_ACCOUNTS='{account}'
SUPERADMIN_PASS={creds['admin']}
""")
if not (private/"local.pem").exists():
    openssl = shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe"
    config = private/"openssl.cnf"
    config.write_text("[req]\ndistinguished_name=dn\n[dn]\n")
    subprocess.run([openssl,"req","-x509","-newkey","rsa:2048","-nodes","-days","14",
        "-keyout",str(private/"local.key"),"-out",str(private/"local.pem"),"-subj","/CN=app.localhost",
        "-addext","subjectAltName=DNS:app.localhost,DNS:admin.localhost,DNS:qr.localhost,DNS:ops.localhost",
        "-config",str(config)],check=True)
nginx = (root/"deploy/nginx.conf").read_text()
assert nginx.count("\n    listen 80;\n")==3
nginx = nginx.replace("\n    listen 80;\n","\n    listen 443 ssl;\n").replace(".example.com",".localhost")
nginx = nginx.replace("https://app.localhost/", "https://app.localhost:18443/").replace("127.0.0.1:8000","api:8000")
extra = """ssl_certificate /etc/nginx/local.pem;
ssl_certificate_key /etc/nginx/local.key;
server { listen 443 ssl default_server; server_name _; return 404; }
server {
    listen 443 ssl;
    server_name ops.localhost;
    location /internal/ {
        proxy_pass http://api:8000;
        proxy_set_header Host $http_host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $remote_addr;
    }
    location / { return 404; }
}
"""
(lab/"nginx.conf").write_text(extra + nginx, newline="\n")
print("prepared isolated backend, TLS and proxy")
(lab/"recovery.conf").write_text((extra+nginx).replace("http://api:8000","http://restored:8000"),newline="\n")
