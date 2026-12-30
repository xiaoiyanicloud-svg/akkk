"""仅检查本轮本机下载的归档。校验内容和路径后展开供断网断言。"""
from pathlib import Path
from zipfile import ZipFile
import json
import re
import sys

base = Path(__file__).resolve().parent / "lab"
arg = sys.argv[1]
assert re.fullmatch(r"[a-z0-9_-]{1,26}", arg)
target = (base / ("unpack-" + arg)).resolve()
assert target.parent == base
with ZipFile(base / (arg + ".zip")) as f:
    assert f.testzip() is None and len(f.namelist()) == len(set(f.namelist()))
    for info in f.infolist():
        assert re.fullmatch(r"(index\.html|(manifest|data)\.json|stickers/sticker-[\w-]+\.svg|assets/[\w.-]+)", info.filename)
        assert target in (target / info.filename).resolve().parents and info.file_size < 50000000
    data = json.loads(f.read("data.json"))
    assert data == json.loads(f.read("manifest.json"))
    for hidden in ("unit_return_loss", "binding_id", "private-sources", "draft_content", "/uploads/",
                   "api/h5/", "source_version_id", "access_token", "warehouse_cost"):
        assert hidden not in f.read("index.html").decode("utf-8")
    f.extractall(target)
    print(arg, [(m["model_code"], m["availability"], (m.get("published_v1") or {}).get("release_no")) for m in data["models"]])
    print("目录", f.namelist()[:9])
