"""合成店铺的正常收件、边界、版本和重复回执测试，仅存脱敏计数。"""
from extras import out,lab,send,v,tokens,cfg
import json,uuid,hashlib,struct,zlib
u=v+'/sources'
mib=1024*1024
key=lambda:uuid.uuid4().hex
role='intake'
login=send('POST','/api/merchant/login','演练账号登录',json={'username':cfg['prefix']+role,'password':cfg['seller']})
tokens[role]=login.json()['access_token']
rows=[]
def test(n,data):
    rows.append(dict(name=n,**data))
    (out/'edge-results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
    print(n,data)
def upload(n,file,body,receipt=None,**kw):
    r=send('POST',u,n,role,data={'receipt_key':receipt or key(),**kw},files={'file':(file,body)})
    j=r.json();row=j.get('receipt',{})
    grant=(row.get('bindings') or [{}])[0]
    test(n,dict(bytes=len(body),status=r.status_code,replay=j.get('idempotent_replay'),redaction=grant.get('redaction_state'),version=row.get('version_no'),message=str(j.get('detail',''))[:100]))
    return r.status_code,row
def inspect(n,row,want=None):
    binding=row['bindings'][0]
    r=send('POST',v+'/guide-intake/inspect',n,role,json=dict(consent=True,bindings=[dict(binding_id=binding['binding_id'],grant_rev=binding['grant_rev'])]))
    j=r.json()
    test(n,dict(status=r.status_code,targets=len(j.get('targets',[])),files=[(f['status'],f.get('reason','')[:100]) for f in j.get('files',[])],message=str(j.get('detail',''))[:110]))
    if want=='denied':
        assert r.status_code in (409,422)
    else:
        assert r.is_success and j["files"][0]["status"]==want, (n,r.status_code)
    return j
def batch():
    for name,ext,size in [('文字','txt',30),('图片','png',10),('视频','mov',15)]:
        raw={'txt':b'normal\n','mov':(lab/'pg/lab/synthetic.mov').read_bytes(),'png':(lab/'files/面板.png').read_bytes()}[ext]
        if ext=='txt':raw=(raw*(size*mib//len(raw)+1))[:size*mib]
        elif ext=='png':
            assert raw[-8:-4]==b'IEND'
            tag=b'tEXt'
            content=b'Comment\0'.ljust(size*mib-len(raw)-12,b'a')
            raw=raw[:-12]+struct.pack('>I',len(content))+tag+content+struct.pack('>I',zlib.crc32(tag+content))+raw[-12:]
        else:
            total=size*mib-len(raw)
            raw+=struct.pack('>I',total)+b'free'+bytes(total-8)
        assert len(raw)==size*mib
        s,row=upload(name+'有效样本','样本.'+ext,raw)
        assert s==200
        check=send('GET',u+'/'+row['source_version_id']+'/download',name+'原样取回',role)
        assert check.is_success and hashlib.sha256(raw).digest()==hashlib.sha256(check.content).digest()
        inspect(name+'收件后整理',row,'image' if ext=='png' else 'unread')
        s,_=upload(name+'比上限多一个字节','超限.'+ext,raw.ljust(size*mib+1,b' '))
        assert s==413
    raw=(lab/'files/标注资料.txt').read_bytes()
    rid=key()
    s,a=upload('单独收件','原版.txt',raw,rid)
    assert s==200
    s,b=upload('原样重放','原版.txt',raw,rid)
    assert s==200 and a['source_version_id']==b['source_version_id']
    s,c=upload('同键变更脱敏状态','原版.txt',raw,rid,redaction_state='pending')
    assert s==409
    s,_=upload('同键改内容','原版.txt',raw+b'2',rid)
    assert s==409
    s,b=upload('脱敏待核','待核.txt',raw,redaction_state='pending')
    assert s==200
    inspect('待核脱敏资料整理',b,'denied')
    s,_=upload('未知脱敏状态','不明.txt',raw,redaction_state='unknown')
    assert s==422
    s,c=upload('版本升级','修订.txt',raw+b'2',source_id=a['source_id'],expected_version_no=1)
    assert s==200 and c['version_no']==2
    s,_=upload('过期基线重试','修订.txt',raw+b'3',source_id=a['source_id'],expected_version_no=1)
    assert s==409
    for n,text in [('恰好160000字符',('a'*159+'\n')*1000),('160001字符',('a'*159+'\n')*1000+'a'),('10000行','文本\n'*10000),('10001行','文本\n'*10001),('160000字符但40000行','abc\n'*40000),('单行1800字符','a'*1800),('单行1801字符','a'*1801),('含型号标题的自然文档',(lab/'files/随箱使用说明.txt').read_text(encoding='utf8')),('自然文档增加型号独立行','型号：CQ-07A\n'+(lab/'files/随箱使用说明.txt').read_text(encoding='utf8'))]:
        s,c=upload(n,n+'.txt',text.encode())
        assert s==200
        expected='unread' if n in ('160001字符','10001行','160000字符但40000行','单行1801字符') else 'read'
        result=inspect(n+'整理',c,expected)
        if n.startswith(('含型号','自然文档')):assert len(result['targets'])==2
    test('文件取回核对',dict(sha256_verified=['txt','mov','png']))
if __name__=='__main__':batch()
