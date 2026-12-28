"""只在合成容器运行，不发起推理请求。"""
from multiprocessing import Process, Barrier, Queue
from secrets import token_hex
import os
from app.core.config import settings
from app.core.soft_limiter import soft_limiter

assert settings.ops_environment=="synthetic" and settings.shared_rate_limits
assert settings.database_url.split("@")[-1].startswith("pgcheck:5432/akkk_")
assert not settings.dashscope_api_key and not settings.gemini_api_key

def hit(start, q, identity):
    start.wait(timeout=8)
    n=sum(soft_limiter.allow_ai_live(identity) for _ in range(15))
    q.put((os.getpid(),n))

if __name__=="__main__":
    key="synthetic-"+token_hex(12)
    q=Queue()
    start=Barrier(4)
    workers=[Process(target=hit,args=(start,q,key)) for _ in range(4)]
    for p in workers:p.start()
    outcomes=[q.get(timeout=20) for _ in workers]
    for p in workers:
        p.join(8)
        assert p.exitcode==0
    assert len({pid for pid,n in outcomes})==4 and sum(n for pid,n in outcomes)==20
    assert not soft_limiter.allow_ai_live(key) and soft_limiter.allow_ai_live(key+"-other")
    print("PASS 4 processes, same volume: 20/60 allowed, exhausted in parent, separate identity unaffected",outcomes)
