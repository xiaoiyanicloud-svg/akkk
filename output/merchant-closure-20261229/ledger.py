"""仅向八家演练店所在的合成 API 发请求。默认门禁重开后，按正式入口核对事件。"""
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import httpx

root=Path(__file__).resolve().parent
def load(name):
    return json.loads((root/'lab'/(name+'.json')).read_text(encoding='utf-8'))

def run():
    assert (root/'lab/mode').read_text(encoding='utf-8-sig').strip()=='disabled'
    assert load('local')['api']=='http://127.0.0.1:18629'
    result={}
    with httpx.Client(base_url='http://127.0.0.1:18629',trust_env=False,timeout=20) as c:
        for who in ['owner','manual','amazon','natural','intake','revise','boxing']:
            receipt=load(who+'-published')
            online=load(who+'-public'+str(receipt['receipt']['publication']['release_no']))
            pid,entry=online['product_id'],online['entry_code']
            assert urlsplit(receipt['href']).path=='/g/'+entry
            jump=c.get('/g/'+entry)
            assert jump.status_code==302 and jump.headers['cache-control']=='no-store'
            dest=urlsplit(jump.headers['location'])
            assert dest.hostname=='127.0.0.1'
            if who=='manual':
                assert not dest.path.endswith('/tasks')
                assert c.get('/api/h5/models/'+dest.path.rsplit('/',1)[-1]).status_code==423
            else:
                assert parse_qs(dest.query)['entry']==[entry]
            r=c.get('/api/h5/models/'+pid+'/published',params={'entry':entry,'lang':'zh'})
            print(who,jump.status_code,r.status_code,flush=True)
            if who=='manual':
                assert r.status_code==423 and 'directory' not in r.json()
                result[who]=dict(status=423)
                continue
            assert dest.path=='/s/'+pid+'/tasks'
            assert r.status_code==200 and r.headers['cache-control']=='no-store'
            v=r.json()
            assert v['event_id']==online['event_id'] and v['product_id']==pid
            projection=lambda view:[(t['item_id'],t['rev'],t['title']) for t in view['directory']['targets']]
            assert projection(v)==projection(online)
            result[who]=dict(status=200,version=v['release_no'],event=v['event_id'],targets=len(projection(v)))
        live=load('revise-public3')
        args=dict(model_id=live['product_id'],entry_code=live['entry_code'],publication_id=live['event_id'],
                  audience_key=live['audience_key'],lang='zh')
        def event(kind='SCAN',**kw):
            return c.post('/api/h5/events',json={**args,'event_type':kind,'client_event_id':'demo-1229-'+kind,**kw})
        old=event(publication_id=load('revise-public2')['event_id'])
        assert old.status_code==409
        for category,kind in [('install','INSTALL_DONE'),('fault','FAULT_SOLVED')]:
            t=next(t for t in live['directory']['targets'] if t['category']==category)
            assert t['recordable'] is False
            denied=event(kind,task_ref=t['item_id'],result_basis='user_explicit_confirmed')
            print(category,denied.status_code,flush=True)
            assert denied.status_code==422 and '不能计入操作完成' in denied.json()['detail']
        first,again=event(),event()
        assert first.status_code==again.status_code==201
        assert first.json()['id']==again.json()['id'] and again.json()['deduplicated']
        assert first.json()['publication_id']==live['event_id']
        result['event_test']={'client':'httpx 本地合成请求','scan':201,'unique_receipts':1,'old':409,'checklist':422,'reference_fault':422}
        (root/'readback.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print('PASS 当前 6 款、停发 1 款、旧版拒绝、局部结果不计成功、扫码重放同回执')
if __name__=='__main__':
    run()
