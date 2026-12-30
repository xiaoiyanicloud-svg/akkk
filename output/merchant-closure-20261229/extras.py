"""核对未被现成套件正向触达的接口。原件、临时密码和凭据不写证据。"""
from pathlib import Path
import json,re,sys
from urllib.parse import urlsplit
import httpx
out=Path(__file__).resolve().parent
lab=out/'lab'
def load(k):return json.loads((lab/(k+'.json')).read_text(encoding='utf8'))
cfg=load('local')
assert sys.argv[1:]==['--copy','http://127.0.0.1:18639'] and cfg['api']=='http://127.0.0.1:18629'
cfg['api']=sys.argv[2]
probes=[]
paths=load('../endpoints')
def record(route,status,check):
    print(route,status,check,flush=True)
    probes.append(json.dumps([route,status,check],ensure_ascii=False))
client=httpx.Client(base_url=cfg['api'],trust_env=False,timeout=30)
def send(m,p,check,role='',**kw):
    headers={}
    if role:headers['Authorization']='Bearer '+tokens[role]
    r=client.request(m,p,headers=headers,**kw)
    path=next(e['route'] for e in paths if e['route'].startswith(m+' ') and re.fullmatch(e['regex'],p))
    record(path,r.status_code,check)
    return r
tokens={}
for who in ('revise','cs','manual','amazon'):
    login=send('POST','/api/merchant/login','演练账号登录',json={'username':cfg['prefix']+who,'password':cfg['cs' if who=='cs' else 'seller']})
    assert login.status_code==200
    tokens[who]=login.json()['access_token']
v='/api/v1/merchant'
def extra():
    pub=load('revise-published')['receipt']['publication']
    version=load('revise-public'+str(pub['release_no']))
    pid=pub['product_id']
    assert pid==version['product_id']
    for p in ('/internal/','/internal/assets/app.js'):
        r=send('GET',p,'运营静态页面或脚本')
        assert r.status_code==200 and len(r.content)>90
    r=send('GET','/api/h5/models/'+pid+'/sticker.svg','本款样贴')
    assert b'<svg' in r.content and version['entry_code'] in r.text
    r=send('GET','/api/merchant/support/products','本店客服可选正式产品','cs')
    assert [pid]==[x['id'] for x in r.json()]
    r=send('GET',v+'/extractions','提取轮次列表','revise')
    assert isinstance(r.json()['items'],list)
    raw=(lab/'files'/'面板.png').read_bytes()
    r=send('POST',v+'/media/upload','合成图片上传','revise',files={'file':('panel.png',raw,'image/png')})
    assert r.is_success and r.json()
    base=v+'/products/'+pid
    r=send('GET',base+'/candidates','候选历史','revise');assert any(x['snapshot_id']==pub['snapshot_id'] for x in r.json()['items'])
    receipt=base+'/publications/receipts/'+pub['request_key']
    r=send('GET',receipt,'签发请求键找回原回执','revise')
    assert r.is_success and pub['event_id'] in r.text
    media=base+'/candidates/'+pub['snapshot_id']+'/media/'+urlsplit(version['directory']['device_url']).path.split('/')[-1]
    path={'audience_key':version['audience_key']}
    r=send('GET',media,'候选整机图','revise',params=path)
    if r.status_code==409:
        print('已签发的候选已不再可试走，改查以最新正式版为基线的新候选。')
        import secrets
        body=dict(base_event_id=pub['event_id'],request_key=secrets.token_hex(15),retain_from_base=True,
                  selected_items=[dict(item_id=t['item_id'],rev=t['rev'],audience_keys=[version['audience_key']]) for t in version['directory']['targets']])
        new=send('POST',base+'/candidates','同款私有复核，不签发','revise',json=body)
        if not new.is_success:print(new.json().get('detail'))
        snap=new.json()['snapshot']
        media=media.replace(pub['snapshot_id'],snap['snapshot_id'])
        r=send('GET',media,'当前候选整机图','revise',params=path)
    assert r.is_success and r.headers['content-type'].startswith('image/')
    for role in ('cs','manual'):
        for url,params in [(receipt,{}),(media,path),(base+'/candidates',{})]:
            r=send('GET',url,'客服或同型号其他店不能读本店私有对象',role,params=params)
            assert r.status_code in (403,404)
    r=send('GET','/api/h5/models/'+pid+'/published','核对服务备注已恢复中性',params={'entry':version['entry_code'],'lang':'zh'})
    assert r.is_success and '一律免费' not in r.text and r.json()['event_id']==pub['event_id']
    print('PASS 正式读取、入口、服务联系、媒体与跨店核对')
if __name__=='__main__':
    extra()
    (out/'probes.jsonl').write_text('\n'.join(probes)+'\n',encoding='utf8')
