"""只核对已完成的本地验收证据，不接触测试数据库。"""
import re
from pathlib import Path

root = Path(__file__).resolve().parent
def read(file):
    return (root / file).read_text(encoding="utf-8-sig")

for label in ("default-legacy", "accepted-browser", "complete","workers-verified","guard", "final-admin-types",
              "final-admin-build", "final-frontend-types", "final-frontend-build"):
    assert read(label+".log").rstrip().endswith("exit=0"), label
log = read("accepted-browser.log")
tests = re.findall(r"^TEST (.+)$", read("accepted-browser.log"), re.M)
assert len(tests) == 31 and len(set(tests)) == 31
checks = dict(re.findall(r"redacted responses (\w+) (\d+)", log))
assert checks == {"L2":"9", "T8":"9", "M4":"9", "Q7":"16"}
for name in ("follow", "ops", "quality", "onboarding", "inspection", "pilot"):
    for width in (600, 900, 1440):
        assert f'{name} {width} {{"outer":{width},"inner":{width},"problems":[]}}' in log
assert "PASS 65 delayed real queue" in read("accepted-browser.log")
race = re.findall(r"PASS 两位客服并发 \[ (\d+), (\d+) \]", read("default-legacy.log"))
assert len(race) == 1 and sorted(map(int, race[0])) == [200,409]
assert "撤权后 横条 客服 409 买家 200" in read("default-legacy.log")
assert "撤权后 圆环 客服 200 买家 200" in read("default-legacy.log")
buttons = re.findall(r'data-src="([^"]+)"',read("gallery.html"))
refs = [p for p in buttons if p.startswith("../../docs")]
shots = set(buttons) - set(refs)
assert "PASS R05 two slow real reads" in log
assert "os.environ['GUIDE_RELEASE_MODE']='local'" in read("walk.py")
assert "assert guide_directory.release_enabled()" in read("resume.py")
assert all("GUIDE_PROTOCOL_VERIFIED" not in read(file) for file in ("server.py","resume.py","walk.py"))
assert len(shots)==193 and len(refs)==6
for path in buttons:
    data = (root / path).read_bytes()
    assert data[:8]==b'\x89PNG\r\n\x1a\n' and int.from_bytes(data[16:20],"big")==int(path.split("-")[-1][:-4]),path
print("Verified 31 scenarios, 4 product categories, 6 work pages x 3 widths, 43 scoped cases.")
print("Verified gallery PNG links and widths:",len(shots),"implemented,",len(refs),"prototype references.")
