"""多进程与 PostgreSQL 真并发，独立于基线记录生成新合成商家。"""
from threading import Barrier
from verify import (api, post, ops, login, V, credential, key, Q7, SimpleNamespace,
                    actor, ThreadPoolExecutor, code, admin, base, state)
from collections import Counter

def compete(call):
    gate=Barrier(6)
    def hit(i):
        gate.wait(timeout=10)
        return call(i)
    with ThreadPoolExecutor(6) as pool:
        rows=list(pool.map(hit, range(6)))
    print("status",dict(Counter(r.status_code for r in rows)))
    return rows

login()
prefix="c"+key()[:8]
form=dict(request_key=key(),reference="RACE-"+prefix,name="并发验收"+prefix,
    username=prefix+"owner",password=credential["owner"],channel="STANDARD_DIRECT",
    identity=True,brand=True,contact=True,owner=True)
responses=compete(lambda _:ops.post("/internal/api/onboarding",json=form,
                      headers={"Origin":base["ops"],"X-Ops-CSRF":state["csrf"]}))
assert all(r.status_code in (200,409) for r in responses)
success=[r.json() for r in responses if r.status_code==200]
assert sum(not v["replayed"] for v in success)==1
assert len({v["merchant_id"] for v in success})==1
assert post("onboarding",form).json()["replayed"]
queue=code(ops.get("/internal/api/queue"),200).json()["items"]
assert sum(prefix in str(item) for item in queue)==1
post("logout",{})
print("PASS concurrent onboarding, single organization and identical replay")
owner=actor(prefix+"owner")
api.post(V+"/users",owner,dict(username=prefix+"cs",password=credential["owner"]))
p=Q7(SimpleNamespace(api=api,prefix=prefix,owner=owner,cs=actor(prefix+"cs")))
rel=p.prepare("圆环")
rel.exercise()
payloads=[rel.payload() for i in range(6)]
responses=compete(lambda i:admin.post(p.path+"/publications",json=payloads[i],
                          headers={"Authorization":"Bearer "+owner["access_token"]}))
assert sorted(r.status_code for r in responses)==[200]+[409]*5
winner=next(i for i,r in enumerate(responses) if r.status_code==200)
pub=responses[winner].json()["publication"]
assert pub["release_no"]==1
assert len(api.get(p.path+"/publications",owner)["items"])==1
assert p.post("/publications",payloads[winner])["publication"]==pub
p.event=pub["event_id"]
p.entry=p.pid
assert p.read(target="lookup",variant="圆环")["lookup"]["answer"]["marking"]=="Q7-A"
print("PASS competing releases, single event, receipt and buyer read",p.event)
