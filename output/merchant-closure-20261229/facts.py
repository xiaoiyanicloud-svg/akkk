"""只读检查本轮合成库、签发凭据、回读记录、交付件和源码。输出不含私有文件和登录态。"""
from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import csv
import json
import sqlite3
import struct
import zipfile

out=Path(__file__).resolve().parent
lab=out/'lab'
repo=out.parents[1]
def load(k):
    return json.loads((lab/(k+'.json')).read_text(encoding='utf8'))

def check_sources():
    lines=(out/'source.sha256').read_text(encoding='utf-8-sig').splitlines()
    counts=Counter()
    for line in lines:
        digest,fn=line.split('  ',1)
        raw=(repo/fn).read_bytes()
        assert sha256(raw).hexdigest()==digest.lower(),fn
        for root in ('trial','suite','verified-scale/lab','regression-scale/lab/extra'):
            if root=='suite' and fn.split('/')[0] in ('frontend','admin','shared'):
                continue
            expected=raw
            if root not in ('trial','suite') and fn in ('admin/vite.config.ts','frontend/vite.config.ts'):
                expected=raw.replace(b'    plugins: [vue()',b"    cacheDir: '.audit-vite',\n    plugins: [vue()")
            assert (lab/root/fn).read_bytes()==expected,(root,fn)
            counts[root]+=1
    assert len(lines) >= 238 and len({line.split('  ', 1)[1] for line in lines})==len(lines)
    return dict(files=len(lines),copies=counts)

def check_db():
    db=sqlite3.connect((lab/'trial/backend/data/journey.db').as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    tables={n:db.execute('select count(*) from '+n).fetchone()[0] for n, in db.execute("select name from sqlite_master where type='table'")}
    assert len(tables)==18 and tables['merchants']==8 and tables['product_models']==10
    assert not db.execute('pragma foreign_key_check').fetchall()
    assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
    names={load(k+'-published')['receipt']['publication']['product_id']:k for k in ('owner','manual','amazon','natural','intake','revise','boxing')}
    assert len(names)==7
    ledger,previous,seen=[],{},set()
    for p in db.execute('select * from publications order by occurred_at'):
        pid=p['product_id']
        assert p['previous_event_id']==previous.get(pid)
        previous[pid]=p['event_id']
        ids=json.loads(p['check_ids'])
        assert len(ids)==len(set(ids)) and not seen.intersection(ids)
        seen.update(ids)
        distinct=set()
        for uid in ids:
            row=db.execute('select * from release_checks where check_id=?',(uid,)).fetchone()
            assert row and all(row[c]==p[c] for c in ('merchant_id','product_id','manifest_digest','snapshot_id'))
            assert row['result']=='pass' and row['executor_kind']=='human_trial'
            distinct.add((row['audience_key'],row['case_key']))
            same=db.execute("select count(*) from release_checks where snapshot_id=? and case_key=? and audience_key=? and result='completed' and executor_kind='trial_session' and manifest_digest=? and merchant_id=?",
                 (p['snapshot_id'],row['case_key'],row['audience_key'],p['manifest_digest'],p['merchant_id'])).fetchone()[0]
            assert same>=1
        assert len(distinct)==len(ids)
        assert bool(ids)==(p['action']=='publish')
        ledger.append(dict(shop=names[pid],action=p['action'],version=p['release_no'],event=p['event_id'],previous=p['previous_event_id'],checks=len(ids)))
    assert len(seen)==77 and tables['publications']==11
    assert [r['checks'] for r in ledger if r['action']=='publish']==[10,3,4,7,13,13,4,13,10]
    result=json.loads((out/'readback.json').read_text(encoding='utf8'))
    shops,tokens,group=set(),set(),defaultdict(list)
    for pid,k in names.items():
        model=db.execute('select * from product_models where id=?',(pid,)).fetchone()
        assert model['state_event_id']==previous[pid]
        if k=='manual':
            assert previous[pid].startswith('sus_') and result[k]=={'status':423}
        else:
            assert previous[pid]==result[k]['event']==load(k+'-published')['receipt']['publication']['event_id']
            assert result[k]['status']==200
        entry=db.execute("select * from product_entries where product_id=? and kind='primary'",(pid,)).fetchone()
        assert entry['merchant_id']==model['merchant_id'] and entry['status']=='active'
        assert load(k+'-published')['href'].endswith('/g/'+entry['token_key'])
        assert '一律免费' not in json.dumps(json.loads(model['config_json']),ensure_ascii=False)
        group[model['code']].append(k)
        shops.add(model['merchant_id'])
        tokens.add(entry['token_key'])
    assert len(shops)==len(tokens)==7 and len(group['CQ-07A'])==5
    assert db.execute("select count(*) from product_entries where status='reserved'").fetchone()[0]==3
    assert db.execute("select count(*) from product_models where state_event_id is null").fetchone()[0]==3
    assert tables['telemetry_events']==1 and tables['claim_tickets']==0
    scan=db.execute("select * from telemetry_events").fetchone()
    assert scan['publication_id']==result['revise']['event'] and scan['event_type']=='SCAN'
    assert scan['client_event_id']=='demo-1229-SCAN'
    checks=[dict(row) for row in db.execute("select executor_kind,result,count(*) as n from release_checks group by executor_kind,result order by executor_kind,result")]
    db.close()
    return dict(integrity='ok',tables=tables,product_groups=group,ledger=ledger,linked_human_checks=len(seen),check_counts=checks,distinct_primary_entries=len(tokens),active_guides=6)

def check_artifacts():
    exports={}
    for k in ['offline1','offline2','amazon','stopped']:
        zpath=lab/(k+'.zip')
        with zipfile.ZipFile(zpath) as z:
            assert z.testzip() is None and set(z.namelist())>={'index.html','data.json','manifest.json'}
            index=z.read('index.html').decode()
            bundle=json.loads(z.read('data.json'))
            assert bundle==json.loads(z.read('manifest.json')) and len(bundle['models'])==1
            raw=json.dumps(bundle,ensure_ascii=False)+index
            assert all(n not in raw for n in ['support_proof','private-sources','source_version_id','binding_id','access_token',
              'draft_content','/uploads/','api/h5/','/media/','unit_return_loss','warehouse_cost','一律免费','全部免费补发'])
            model=bundle['models'][0]
            p=model.get('published_v1')
            svgs=[n for n in z.namelist() if n.endswith('.svg')]
            if k=='stopped':
                assert len(z.namelist())==3 and not p and not svgs and model['availability']=='unavailable'
                assert '正面左下角' not in raw and '查看滤芯位置' not in raw
                titles=[]
            else:
                v=load(('amazon' if k=='amazon' else 'revise')+'-public'+('2' if k=='offline2' else '1'))
                assert p['event_id']==v['event_id'] and v['event_id'] in index and model['availability']=='published'
                titles=[t['title'] for t in v['directory']['targets']]
                assert all(t in index for t in titles)
                assert len(svgs)==2 and all(b'<svg' in z.read(n) for n in svgs)
                if k=='amazon':
                    assert 'desk@example.test' not in raw
                else:
                    assert ('正面左下角' in index)==(k=='offline2')
                    assert ('正面右上角' in index)==(k=='offline1')
            exports[k]=dict(titles=len(titles),svg=len(svgs),availability=model['availability'],version=(p or {}).get('release_no'),sha256=sha256(zpath.read_bytes()).hexdigest())
    with zipfile.ZipFile(lab/'bulk.zip') as z:
        bulk=z.namelist()
        assert len(bulk)==1 and b'<svg' in z.read(bulk[0]) and '60x40' in bulk[0]
    assert b'<svg' in (lab/'label.svg').read_bytes()
    size=struct.unpack('>II',(lab/'label.png').read_bytes()[16:24])
    assert min(size)>300
    with (lab/'finance.csv').open(encoding='utf-8-sig') as f:
        sheet=list(csv.reader(f))
    assert len(sheet)==1 and len(sheet[0])==16
    return dict(offline=exports,bulk=bulk,png=size,csv_columns=sheet[0],csv_rows=len(sheet)-1)

if __name__=='__main__':
    facts=dict(baseline='22f7ee4',source=check_sources(),**check_db(),**check_artifacts())
    (out/'facts.json').write_text(json.dumps(facts,ensure_ascii=False,indent=2),encoding='utf8')
    print('PASS',facts['source'],len(facts['tables']),len(facts['ledger']),facts['linked_human_checks'],facts['png'])
