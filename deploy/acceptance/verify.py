"""回环 TLS 真代理验收，客户端仅解析四个本地测试域。运行前先执行 prepare.py。"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import socket
import ssl
import sys
from xml.etree import ElementTree
from types import SimpleNamespace
from urllib.parse import urlsplit, parse_qs
import httpx

root = Path(__file__).resolve().parents[2]
out = root/"output/environment-20261228"
sys.path.insert(0, str(out.parent/"platform-l-20261228/independent-review"))
from review_api import Requests, V, Product, key, picture
from checks_q7 import Q7
import checks_guide as guide

private = out/"private"
credential = json.loads((private/"credentials.json").read_text())
state_path = private/"state.json"
state = json.loads(state_path.read_text()) if state_path.exists() else {}
base = {k:f"https://{k}.localhost:18443" for k in ("qr","admin","ops","app")}
resolve = socket.getaddrinfo
def loopback(host, port, *a, **kw):
    assert host in {k+".localhost" for k in base} and int(port)==18443, host
    return resolve("127.0.0.1", port, *a, **kw)
socket.getaddrinfo = loopback
ctx = ssl.create_default_context(cafile=str(private/"local.pem"))
def client(domain):
    return httpx.Client(base_url=base[domain], trust_env=False, verify=ctx, timeout=40,
                        limits=httpx.Limits(max_keepalive_connections=0))
ops, admin, app, qr = [client(k) for k in ("ops","admin","app","qr")]
def save():
    state_path.write_text(json.dumps(state))
def code(r, expected):
    assert r.status_code==expected, (r.request.url.path, r.status_code, expected)
    return r

def edge():
    for c in (app,admin):
        html = code(c.get("/"),200).text
        script = re.search('src="(/assets/[^"]+.js)"',html)[1]
        assert "javascript" in code(c.get(script),200).headers["content-type"]
        for path in ("/internal/api/queue","/private-ops/runtime","/data/private-sources/x","/private-sources/x","/backups/x"):
            code(c.get(path),404)
    for path in ("/api/merchant/login","/api/v1/merchant/products","/sys-admin/"):
        code(app.get(path),404)
    code(admin.get("/api/v1/merchant/users"),401)
    code(qr.get("/healthz"),200)
    code(qr.get("/internal/api/queue"),404)
    code(qr.get("/api/v1/merchant/products"),302)
    code(ops.get("/api/h5/models/x"),404)
    code(ops.get("/internal/api/queue"),401)
    code(app.get("/",headers={"host":"unrecognized.localhost"}),404)
    print("PASS TLS, two SPA assets, role/tenant routes, private paths and health")
    # 同样的 21 MiB 体积，只有两条商家原件入口允许通过代理。
    data = b"x"*(21*1024*1024)
    code(app.post("/api/h5/upload",content=data),413)
    for path in (V+"/sources",V+"/products/demo/guides/manual/materials/manual"):
        code(admin.post(path,content=data),401)
        code(admin.post(path,content=data+b"x"*(15*1024*1024)),413)
    print("PASS 20/35 MiB proxy boundaries")
def post(action, body, expected=200, **kw):
    h={"Origin":base["ops"], "X-Ops-CSRF":state.get("csrf",""), **kw}
    return code(ops.post("/internal/api/"+action,headers=h,json=body),expected)
def login():
    body=dict(username="test_operator",password=credential["ops"])
    post("login",body,403,Origin=base["app"])
    response=post("login",body)
    cookie=response.headers["set-cookie"].lower()
    assert all(k in cookie for k in ("secure","httponly","samesite=strict","path=/internal"))
    state["csrf"]=response.json()["csrf"]
    state["old_cookie"]=ops.cookies["ak_ops_id"]
    post("logout",{},403,**{"X-Ops-CSRF":"wrong"})
    with ThreadPoolExecutor(8) as pool:
        assert all(pool.map(lambda _: code(ops.get("/internal/api/queue"),200).json().get("items") is not None,range(16)))
    print("PASS secure cookie, origin, CSRF and 16 parallel session reads")
class Route:
    def request(self,method,path,**kw):
        return (app if path.startswith("/api/h5/") else admin).request(method,path,**kw)
class Http(Requests):
    def log(self, **data):
        with (out/"trace.jsonl").open("a",encoding="utf8") as f:
            print(json.dumps(data,ensure_ascii=False),file=f)
api=Http(Route(),"docker")
def onboard(prefix):
    for owner,cs,channel in [("owner","cs","STANDARD_DIRECT"),("other","othercs","AMAZON_PURE_SUPPORT")]:
        form=dict(request_key=key(),reference="CHECK-"+prefix+owner,name="合成商家"+prefix+owner,
                  username=prefix+owner,password=credential["owner"],channel=channel,
                  identity=True,brand=True,contact=True,owner=True)
        first=post("onboarding",form).json()
        second=post("onboarding",form).json()
        assert second["replayed"] and first["merchant_id"]==second["merchant_id"]
        post("onboarding",dict(form,name="冲突示例"),409)
        account=actor(prefix+owner)
        api.post(V+"/users",account,dict(username=prefix+cs,password=credential["owner"]))
    print("PASS two synthetic organizations, duplicate receipts and 409 conflict")
def actor(name):
    return api.post("/api/merchant/login",None,dict(username=name,password=credential["owner"]))
def actors():
    prefix=state["prefix"]
    return SimpleNamespace(api=api,prefix=prefix,**{k:actor(prefix+k) for k in ("owner","other","cs","othercs")})
def check(p,mark):
    view=p.read(target="lookup",variant="圆环")
    assert view["lookup"]["answer"]["marking"]==mark
    ctx={k:view[k] for k in ("event_id","entry_code","variant","lang","pack","spec")}
    header={"Authorization":"Bearer "+p.cs["access_token"],"X-Guide-Proof":view["support_proof"]}
    desk=code(admin.get(p.support,params={**ctx,"channel":"direct"},headers=header),200).json()
    if mark=="B73-A":
        assert not desk["link"] and "://" not in json.dumps(desk)
    else:
        assert urlsplit(desk["link"]).path=="/g/"+p.entry
    code(admin.get(p.support,params={**ctx,"variant":"横条"},headers=header),409)
    product=next(m for m in api.get(V+"/workspace",p.owner)["products"] if m["id"]==p.pid)
    assert product["channels"][0]["entry_url"]==base["qr"]+"/g/"+p.entry
    if mark=="B73-A":
        state["prior_scope"]=dict(ctx,proof=view["support_proof"])
    media=view["lookup"]["panels"][0]["photo_url"]
    r=code(app.get(media),200)
    assert "no-store" in r.headers["cache-control"] and r.content==picture("圆环")
    for size in ("50x30","60x40"):
        svg=code(app.get("/api/h5/models/"+p.pid+"/sticker.svg",params=dict(size=size)),200)
        assert "no-store" in svg.headers["cache-control"]
        tag=ElementTree.fromstring(svg.content)
        assert tag.get("data-scan-url")==base["qr"]+"/g/"+p.entry
        w,h=size.split("x")
        assert (tag.get("width"),tag.get("height"))==(w+"mm",h+"mm")
    print("PASS sticker SVG size and destination, 50x30 and 60x40")
    r=code(qr.get("/g/"+p.entry,params={"entry":"wrong","sample_receipt":"fake","lang":"zh"}),302)
    dest=urlsplit(r.headers["location"])
    assert dest.scheme=="https" and dest.netloc=="app.localhost:18443" and dest.path==f"/s/{p.pid}/tasks"
    assert parse_qs(dest.query)=={"entry":[p.entry],"lang":["zh"]} and "no-store" in r.headers["cache-control"]
    code(app.get(dest.path),200)
    print("PASS publication, scoped support, sticker 302 and media",mark,p.event)
    return media
def blocked(env):
    sample=guide.CUP
    _,binding=api.upload(env.owner,"合成杯子.txt",sample.manual)
    grant=api.grant(env.owner,binding,purpose_tags=["operation","manual"])
    body=guide.request_for([grant],model=sample.code)
    read=api.post(guide.INSPECT,env.owner,body)
    rows=[{**guide.target_payload(t),"visibility":["public","assistant"]} for t in read["targets"]]
    assert rows
    draft=api.post(guide.ADOPT,env.owner,dict(**body,request_key=key(),digest=read["digest"],
                   name=sample.name,brand=sample.brand,targets=rows))
    p=Product(env,draft["product_id"])
    assert all(not t["approved"] for t in draft["targets"])
    items=[dict(item_id=t["item_id"],rev=t["rev"],person=env.owner["user"]["username"],
                confirmed=True,visibility=t["visibility"],duties=t["required_duties"]) for t in draft["targets"]]
    review=p.post("/guide-review",{"items":items})
    assert all(t["approved"] and t["valid"] for t in review["targets"])
    choices=[dict(item_id=t["item_id"],rev=t["rev"],audience_keys=review["audience_keys"]) for t in review["targets"]]
    rejection=p.post("/candidates",dict(base_event_id=None,retain_from_base=True,selected_items=choices),422)
    print("T8",rejection.get("detail"))
    p.unissued()
    print("PASS T8 approved, protected protocol 422, no release")
    assert "尚不支持新版指南试走与签发" in rejection["detail"]

def pair():
    login()
    state["prefix"]="env"+key()[:7]
    save()
    onboard(state["prefix"])
    env=actors()
    blocked(env)
    for other,mark in [(False,"Q7-A"),(True,"B73-A")]:
        p=Q7(env,other=other)
        p.publish()
        media=check(p,mark)
        api.get(p.support,env.cs if other else env.othercs,status=404)
        state[mark]=dict(pid=p.pid,entry=p.entry,event=p.event,media=media,other=other)
        save()
        if other:
            api.grant(p.owner,p.images["圆环"],decision="revoke")
            revoked(p,media)
    verify_saved()
def revoked(p,media):
    code(app.get(media),403)
    r=app.get(p.public,params=dict(entry=p.entry,lang="zh",target="lookup",variant="圆环"))
    assert r.status_code in (200,409) and "B73-A" not in r.text, r.status_code
    ctx=dict(state["prior_scope"])
    headers={"Authorization":"Bearer "+p.cs["access_token"],"X-Guide-Proof":ctx.pop("proof")}
    code(admin.get(p.support,params=ctx,headers=headers),409)
    print("PASS former support proof refused, withdrawn image 403 and no revoked answer",p.event)
def verify_saved():
    env=actors()
    for mark in ("Q7-A","B73-A"):
        data=state[mark]
        p=Product(env,data["pid"],data["other"])
        p.entry,p.event=data["entry"],data["event"]
        if data["other"]:
            revoked(p,data["media"])
        else:
            assert check(p,mark)==data["media"]
            with ThreadPoolExecutor(8) as pool:
                rows=list(pool.map(lambda _: p.read(target="lookup",variant="圆环")["event_id"],range(24)))
            assert set(rows)=={p.event}
            print("PASS 24 parallel reads same event")
def traffic():
    def submit(i):
        # 每次伪造不同的转发地址，反向代理必须覆盖。
        resp=app.post("/api/h5/upload",files={"file":("test.png",picture("圆环"),"image/png")},
                 headers={"X-Real-IP":"192.0.2."+str(i+1),"X-Forwarded-For":"192.0.2."+str(i+1)})
        return resp
    with ThreadPoolExecutor(12) as pool:
        results=list(pool.map(submit,range(40)))
    counts=Counter(r.status_code for r in results)
    assert counts=={200:30,429:10}, counts
    upload=next(r for r in results if r.status_code==200)
    assert all(v in upload.headers["set-cookie"].lower() for v in ("httponly","secure","samesite=strict"))
    url=upload.json()["url"]
    # 仅原浏览器持有短期凭据，未提交前商家域和另一买家窗口均不可查看。
    with client("app") as another:
        for c in (admin,another):
            denied=code(c.get(url),404)
            assert "no-store" in denied.headers["cache-control"]
    r=code(app.get(url),200)
    assert r.headers.get_list("access-control-allow-origin")==["*"]
    assert "no-store" in r.headers["cache-control"] and r.headers["content-type"]=="image/jpeg"
    print("PASS 40 parallel uploads, 30 accepted, 10 throttled, forged headers ignored, uploader 200, admin/other 404, no-store, single CORS header")
def restarted():
    code(ops.get("/internal/api/queue",headers={"Cookie":"ak_ops_id="+state["old_cookie"]}),200)
    assert app.post("/api/h5/upload",files={"file":("test.png",picture("圆环"),"image/png")}).status_code==429
    print("PASS restarted engine, persisted ops cookie and shared upload window")
def recovered():
    code(ops.get("/internal/api/queue",headers={"Cookie":"ak_ops_id="+state["old_cookie"]}),401)
    login()
    rows=code(ops.get("/internal/api/queue"),200).json()["items"]
    assert all(any(item.get("event_id")==state[k]["event"] for item in rows) for k in ("Q7-A","B73-A"))
    verify_saved()
    post("logout",{})
    code(ops.get("/internal/api/queue",headers={"Cookie":"ak_ops_id="+state["old_cookie"]}),401)
    print("PASS runtime cookie excluded, restored queue, new login and logout")
if __name__=="__main__":
    for action in sys.argv[1:]:
        {"restart":restarted,"edge":edge,"pair":pair,"traffic":traffic,"recovered":recovered,"read":verify_saved}[action]()
