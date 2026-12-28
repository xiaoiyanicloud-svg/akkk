"""扫码事件并发重试只允许产生一条记录。"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from verify import app, state, key, code

sample=state["Q7-A"]
def send(body):
    return app.post("/api/h5/events",json=body,headers={"User-Agent":"Mozilla/5.0 synthetic-test"})

def run(i):
    body=dict(model_id=sample["pid"],entry_code=sample["entry"],event_type="SCAN",
              publication_id=sample["event"],client_event_id=key(),device_fp_hash="test_device")
    gate=Barrier(12)
    def submit(_):
        gate.wait(20)
        return send(body)
    with ThreadPoolExecutor(12) as pool:
        rows=list(pool.map(submit,range(12)))
    statuses=Counter(r.status_code for r in rows)
    print(i,dict(statuses))
    assert statuses=={201:12}
    receipts=[r.json() for r in rows]
    assert sum(not r["deduplicated"] for r in receipts)==1
    assert all(r["client_event_id"]==body["client_event_id"] for r in receipts)
    assert all({**r,"deduplicated":True}=={**receipts[0],"deduplicated":True} for r in receipts)
    ids={r["id"] for r in receipts}
    assert len(ids)==1 and None not in ids
    assert code(send(body),201).json()["id"] in ids
    code(send(dict(body,publication_id="outdated")),409)
    return ids.pop()

assert len({run(i) for i in range(5)})==5
print("PASS 60 parallel scans, five event IDs, replay IDs stable, obsolete version 409")
