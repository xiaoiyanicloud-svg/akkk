"""仅在本轮 PG 合成库通过回环自签 TLS 验证入口登记。命令 create / read。"""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from pathlib import Path
from threading import Barrier
import sys
here=Path(__file__).resolve().parent
work=here/'lab/pg-scale'
assert sys.argv[1:] in (['create'],['read'])
sys.path.insert(0,str(work))
from verify import admin, app, qr, actor, base, code, state, V
assert base['admin']=='https://admin.localhost:19630'
s=state['Q7-A']
pid=s['pid']
path=V+'/products/'+pid+'/entries'
auth={'Authorization':'Bearer '+actor(state['prefix']+'owner')['access_token']}
def rows():
    return code(admin.get(V+'/entries',headers=auth,params={'product_id':pid}),200).json()['items']
token='service-'+s['event'].lower().replace('_','-')
before=rows()
primary=[e for e in before if e['kind']=='primary']
assert len(primary)==1 and primary[0]['token_key']==s['entry']
if sys.argv[1]=='create':
    assert not any(e['token_key']==token for e in before)
    body=dict(expected_event_id=s['event'],channel_limit='STANDARD_DIRECT',token_key=token)
    code(admin.post(path,headers=auth,json={**body,'kind':'primary'}),422)
    code(admin.post(path,headers=auth,json={**body,'expected_event_id':'stale-v0'}),409)
    assert len(rows())==len(before)
    gate=Barrier(6)
    def run(i):
        gate.wait(timeout=15)
        return admin.post(path,headers=auth,json={**body,'token_key':token.upper() if i%2 else token}).status_code
    with ThreadPoolExecutor(6) as pool:
        counts=Counter(pool.map(run,range(6)))
    print('并发登记',dict(counts))
    assert counts=={200:1,409:5}
    assert len(rows())==len(before)+1
    print('PASS 不允许第二个主码，旧事件 409，同名及大小写并发只有一笔成功')
records=rows()
assert [e for e in records if e['kind']=='primary']==primary
added=[e for e in records if e['token_key']==token]
assert len(added)==1 and added[0]['status']=='active' and added[0]['kind']=='channel_entry'
for ent in [token,s['entry']]:
    code(qr.get('/g/'+ent,follow_redirects=False),302)
    view=code(app.get('/api/h5/models/'+pid+'/published',params={'entry':ent,'target':'lookup','lang':'zh','variant':'圆环'}),200).json()
    assert view['entry_code']==ent and view['event_id']==s['event']
    assert view['lookup']['answer']['marking']=='Q7-A'
print('PASS 只有一个主码和一条新增记录，两个入口经过 302 回到同一版并查到 Q7-A')
