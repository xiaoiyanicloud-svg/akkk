"""HTTP 回环集成复测。所有产品、原件、权限、核准与试走均只走 API。"""
from pathlib import Path
import json,os,sys,httpx
from types import SimpleNamespace
home=Path(__file__).resolve().parent
lab=home/'lab'
assert Path.cwd().resolve()==lab
sys.path.insert(0,str(home.parent/'platform-l-20261228'/'independent-review'))
import checks_guide as g
from checks_q7 import Q7
from review_api import Requests, Product, V, only, key, dump
from review_flow import Release, targets
session=json.loads((lab/'http-session.json').read_text())
client=httpx.Client(base_url='http://127.0.0.1:18248',trust_env=False,timeout=25)
class Http(Requests):
    def log(self,**fields):
        with (home/('http-'+session['prefix']+'.jsonl')).open('a', encoding='utf8') as f:
            print(dump(fields),file=f)
api=Http(client,'http')
roles={u:api.post('/api/merchant/login',None,dict(username=session['prefix']+u,password=session['password'])) for u in ('owner','cs','other','othercs')}
env=SimpleNamespace(api=api,prefix=session['prefix'],**roles)
result=lab/('views-'+env.prefix+'.json')
saved=json.loads(result.read_text()) if result.exists() else {}
def save(code,p,view):
    saved[code]=dict(pid=p.pid,entry=p.entry,event=p.event)
    result.write_text(dump(saved),encoding='utf8')
    print(code,p.pid,'signed',view['release_no'],flush=True)
def citable(t):
    return {**g.target_payload(t),'visibility':['public','assistant']}
def verify(p,view,question,witness):
    context={k:view[k] for k in ('lang','pack','spec','variant','entry_code','event_id')}
    context['proof']=view['support_proof']
    answer=p.buyer(question,confirmed=True)
    desk=p.desk(question,**context)
    assert answer['result']==desk['result']=='answer',(answer,desk)
    assert witness in answer['answer'] and witness in desk['reply'] and desk['citation']==answer['citation']['title'],(answer,desk)
    assert answer['event_id']==desk['event_id']==view['event_id']
    p.desk(question,**{**context,'variant':'未发布款'},status=409)
    p.desk(question,**{**context,'proof':'0'*64},status=409)
    p.api.post(p.support+'/assist',env.othercs,{'question':question,**context},404)
    for ask in ['这里能机洗吗','这是其它型号','能免费寄配件吗']:
        for a in (p.buyer(ask),p.desk(ask,**context)):
            assert not a.get('citation') and not a.get('task_ref') and a['result']=='handoff',(ask,a)
    for q in ['冒烟了，怎么用','smoke','starker Rauch']:
        assert p.buyer(q)['result']=='hazard',q
    print('same release, no unsupported reply, denied other tenant/scope:',question,flush=True)
    return context
def exercise(p,draft,unknown):
    items=[dict(item_id=t['item_id'],rev=t['rev'],person=p.owner['user']['username'],
                confirmed=True,visibility=t['visibility'],duties=t['required_duties']) for t in draft['targets'] if not t['approved']]
    reviewed=draft
    if items:
        bad={**items[0],'visibility':[]}
        p.post('/guide-review',{'items':[bad]},(409,422))
        reviewed=p.post('/guide-review',{'items':items})
    assert all(t['approved'] and t['valid'] for t in reviewed['targets'])
    if not session['candidate']:
        choices=[dict(item_id=t['item_id'],rev=t['rev'],audience_keys=reviewed['audience_keys']) for t in reviewed['targets']]
        p.post('/candidates',dict(base_event_id=None,retain_from_base=True,selected_items=choices),422)
        p.unissued()
        print('PASS: protocol closed, no public event')
        return
    class Walk(Release):
        def guide(self,case,view,no_evidence):
            if case.get('requires_safety_ack') and case['path_kind']!='guide_question':
                self.event('ack_safety')
            return super().guide(case,view,no_evidence)
    choices=[dict(item_id=t['item_id'],rev=t['rev'],audience_keys=reviewed['audience_keys']) for t in reviewed['targets']]
    rel=Walk(p,choices)
    p.post('/publications',rel.payload(),422)
    if any(c['path_kind'].startswith('lookup_') for c in rel.cases):
        for case in rel.cases:
            view=rel.start(case)
            path=case['path_kind']
            print('trial',path,case['expected_terminal'],flush=True)
            if path.startswith('lookup_'):out=rel.lookup(path,view)
            elif path.startswith('guide_'):out=rel.guide(case,view,unknown)
            elif path=='unknown_variant':
                rel.event('view_scope_options')
                out=rel.event('confirm_scope_picker')
            else:raise AssertionError(path)
            assert out['progress']['can_pass'] and out['progress']['terminal_state']==case['expected_terminal']
            check=rel.check()
            assert check['trial_session_id']==rel.session_id and check['result']=='pass'
            rel.check_ids.add(check['check_id'])
            api.log(snapshot=rel.snap['snapshot_id'],session=rel.session_id,check=check['check_id'],
                    terminal=case['expected_terminal'],**rel.params)
        assert len(rel.cases)==len(rel.check_ids) and rel.evidence and rel.lookup_answers
        assert {'answer','handoff'}<={a['result'] for q,a in rel.answers}
        assert all(c['latest_result']=='pass' for c in rel.preview()['required_trials'])
    else:rel.exercise(guide=True,no_evidence=unknown)
    if not p.event:p.unissued()
    return rel.sign()
def create(code,name,brand,manual,unknown,images=None,existing=None):
    files=[('合成原件.txt',manual)]+[(n,(home.parent/'platform-l-20261228'/'consumer/art'/n).read_bytes()) for n in (images or [])]
    grants=[]
    pid=existing.pid if existing else None
    for filename,data in files:
        receipt,binding=api.upload(env.owner,filename,data,pid)
        assert binding['product_id']==pid
        grants.append(api.grant(env.owner,binding,purpose_tags=['installation','operation','manual','troubleshooting']))
    payload=g.request_for(grants,model=code)
    api.post(g.INSPECT,env.cs,payload,403)
    api.post(g.INSPECT,env.other,payload,(403,404))
    read=api.post(g.INSPECT,env.owner,payload)
    rows=[citable(t) for t in read['targets']]
    assert read['selected']==code and rows and not read['conflicts'], read['notices']
    req=dict(**payload,request_key=key(),digest=read['digest'],name=name,brand=brand,targets=rows)
    if existing:
        old=api.get(existing.path+'/guide-draft',env.owner)
        req.update(product_id=pid,expected_revision=old['revision'])
    if images:
        req['device_id']=grants[1]['binding_id']
        for row in rows:
            if row['scope']=='accessory':
                row.update(photo_id=grants[4]['binding_id'],wrong_id=grants[5]['binding_id'],wrong_step=1)
            if row['kind']=='checklist':
                row['photo_id']=grants[3]['binding_id']
            if row['kind']=='diagram':
                row['photo_id']=grants[2]['binding_id']
                row['steps'][0].update(x=44,y=45)
    if code=='Q7':
        obj={r['title']:r for r in rows}
        obj['没有出水']['related']=obj['机身图解']['related']=obj['接水']['key']
        obj['开箱核对']['related']=obj['专业交付']['key']
        obj['专业交付']['related']=obj['首次用水']['key']
        obj['首次用水']['prerequisite']='已由专业人员交付'
    if any(v['scope']=='accessory' for v in rows):
        test=next(v for v in rows if v['scope']=='accessory')
        for patch in ({'wrong_step':2},{'wrong_id':test['photo_id']},{'scope':'product'}):
            api.post(g.ADOPT,env.owner,{**req,'request_key':key(),'targets':[{**test,**patch}]},422)
        (lab/('images-'+env.prefix+'.json')).write_text(dump(grants))
    d=api.post(g.ADOPT,env.owner,req)
    assert api.post(g.ADOPT,env.owner,req)['revision']==d['revision']
    api.post(g.ADOPT,env.owner,{**req,'name':'不同名称'},409)
    p=existing or Product(env,d['product_id'])
    api.get(p.path+'/guide-draft',env.other,status=(403,404))
    api.get(p.path+'/guide-draft',env.cs,status=403)
    if not existing:
        p.unissued()
        assert all(not t['approved'] and not t['online'] for t in d['targets'])
    if code=='T8':
        row=next(t for t in d['targets'] if t['category']=='use')
        assert len(row['titles'])==2
        target={**citable(row),'title':row['titles'][1]}
        edit=dict(expected_revision=d['revision'],target=target)
        d=p.post('/guide-edit',edit)
        p.post('/guide-edit',edit,409)
        assert any(t['title']==target['title'] and t['rev']>row['rev'] for t in d['targets'])
    view=exercise(p,d,unknown)
    if view:
        save(code,p,view)
        assert len(view['directory']['targets'])==len(d['targets'])
        if code=='L2' and not existing:
            assert len(d['applicability'])==2
            assert 'applicability' not in dump(view) and '适用性｜' not in dump(view)
            print('PASS private applicability, nothing public')
        return p,view
    return p,None
def reload(code):
    record=saved[code]
    p=Product(env,record['pid'])
    p.entry,p.event=record['entry'],record['event']
    return p,p.read()
samples=[g.CUP,g.LAMP,g.RACK]
for cmd in sys.argv[1:]:
    if cmd=='lookup':
        for foreign in (False,True):
            q=Q7(env,other=foreign)
            v=q.publish()
            save(q.mark,q,v)
            if not foreign:save(q.mark,q,q.publish('横条'))
        continue
    if cmd=='add':
        p,old=reload('L2')
        ctx=verify(p,old,'切换开关','轻触')
        assert p.buyer('调节亮度')['result']=='handoff'
        _,new=create('L2',g.LAMP.name,g.LAMP.brand,'品牌：合成木白\n产品：非联网阅读灯\n型号：L2\n使用教程｜调节亮度｜轻触调节键，按低、中、高三档切换亮度。｜本次档位指示亮起。','能定时吗',existing=p)
        verify(p,new,'调节亮度','三档')
        p.desk('切换开关',status=409,**ctx)
        continue
    if cmd=='verify-water':
        p,view=reload('Q7')
        assert {t['category'] for t in targets(view)}=={'use','install','manual','fault'}
        assert view['directory']['device_url']
        current=api.get(p.path+'/guide-draft',env.owner)
        assert len(current['targets'])==len(targets(view))==10 and all(t['online'] for t in current['targets'])
        assert current['device_source_id'] and 'device_source_id' not in dump(view)
        guides={item['title']:item.get('guidance') for item in targets(view)}
        assert guides['专业交付']=={'preparation':['主机与定位卡','随箱资料']}
        assert guides['接水']=={'stop_condition':'出水异常或无法停止'}
        assert guides['清洁托盘']=={'care':'personal'}
        assert guides['内部维护']=={'care':'professional'}
        assert guides['首次用水'] is None
        print('PASS ten targets, scoped preparation, stop condition, care, other actions unchanged')
        accessory=next(t for t in targets(view) if t['scope']=='accessory')
        first,second=accessory['steps']
        assert not first.get('wrong_url') and second['wrong_url']!=second['photo_url']
        for attr in ('wrong_url','photo_url'):
            image=client.get(second[attr])
            assert image.status_code==200 and image.headers['content-type'].startswith('image/')
        assert view['lookup']['panels'] and not view['lookup'].get('answer')
        assert not p.read(variant='未发布款').get('directory',{}).get('targets')
        assert not p.read(lang='de').get('directory',{}).get('targets')
        assert not p.read(pack='另版').get('directory',{}).get('targets')
        verify(p,view,'接水','轻触')
        continue
    if cmd=='water':
        record=saved['Q7']
        q=Product(env,record['pid'])
        q.entry,q.event=record['entry'],record['event']
        draft=api.get(q.path+'/guide-draft',q.owner)
        if draft['targets']:
            published=exercise(q,draft,'能机洗吗')
            save('Q7',q,published)
            continue
        create('Q7','合成净水机','合成品牌','品牌：合成品牌\n产品：合成净水机\n型号：Q7\n开箱清单｜开箱核对｜主机：外箱内、说明书：上层纸板下｜数量相符。\n配件安装｜装好托盘｜①先核对另配的托盘，确认卡扣齐全，再对准卡槽。②轻推托盘至水平。｜托盘水平。\n使用教程｜接水｜①放好水杯。②轻触接水键。｜水流平稳。｜异常：出水异常或无法停止\n说明书｜机身图解｜图1短线指向接水键。\n故障排查｜提示还亮｜查看提示灯。｜提示已熄灭。\n专业安装｜专业交付｜必须由专业人员安装，交付前请勿操作。｜安装人员完成交付。｜准备：主机与定位卡、随箱资料\n使用教程｜首次用水｜已由专业人员交付，请确认龙头已就位。｜龙头已就位。\n日常保养｜清洁托盘｜取下托盘，擦净后放回。｜托盘清洁干燥。\n专业维护｜内部维护｜请由专业人员处理机内维护。｜服务结果向原店铺核实。\n故障排查｜没有出水｜请先确认是否已按接水教程操作。｜恢复正常出水。','能机洗吗',['library.png','water.png','unpack.png','level.png','tilt.png'],q)
        continue
    s=only(x for x in samples if x.code==cmd)
    if cmd in saved:p,view=reload(cmd)
    else:p,view=create(s.code,s.name,s.brand,s.manual.replace("支板保持展开。","支板保持展开。｜异常：支板无法固定").replace("灯光在开和关之间切换。","灯光在开和关之间切换。｜异常：开关失灵")+("\n适用性｜安装指南｜不适用\n适用性｜故障排查｜适用" if s.code=="L2" else ""),s.unknown,{'T8':['cup.png','locate.png'],'L2':['lamp.png','lamp-manual.png']}.get(cmd))
    if view:
        assert {t['category'] for t in targets(view)}=={'manual','use'}
        assert '出水异常' not in dump(view)
        cond={t.get('guidance',{}).get('stop_condition') for t in targets(view)}
        assert cond=={'T8':{None},'M4':{None,'支板无法固定'},'L2':{None,'开关失灵'}}[cmd]
        verify(p,view,*s.items[0])
        print('PASS',cmd,flush=True)
