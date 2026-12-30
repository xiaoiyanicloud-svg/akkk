"""只读隔离数据库与验收回执。导出合成统计，去除令牌、请求键和原件。"""
import hashlib, json, csv, io, sqlite3, zipfile, struct
from pathlib import Path
from collections import Counter
out=Path(__file__).resolve().parent
lab=out/'lab'
def load(k):return json.loads((lab/(k+'.json')).read_text(encoding='utf8'))
db=sqlite3.connect((lab/'trial/backend/data/journey.db').as_uri()+'?mode=ro',uri=True)
db.row_factory=sqlite3.Row
tables={n:db.execute('select count(*) from '+n).fetchone()[0] for n, in db.execute('select name from sqlite_master where type=?',('table',))}
assert len(tables)==18
assert not db.execute('pragma foreign_key_check').fetchall()
assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
names={load(k+'-published')['receipt']['publication']['product_id']:k for k in ['owner','manual','amazon']}
events=[]
for p in db.execute('select * from publications order by occurred_at'):
    ids=json.loads(p['check_ids'])
    kinds=Counter()
    for uid in ids:
        row=db.execute('select * from release_checks where check_id=?',(uid,)).fetchone()
        assert row and row['snapshot_id']==p['snapshot_id'] and row['merchant_id']==p['merchant_id']
        assert row['manifest_digest']==p['manifest_digest'] and row['result']=='pass'
        kinds[row['executor_kind']]+=1
    events.append(dict(shop=names[p['product_id']],action=p['action'],event=p['event_id'],version=p['release_no'],previous=p['previous_event_id'],checks=dict(kinds),count=len(ids)))
assert [e['count'] for e in events if e['action']=='publish']==[13,3,13,4,3,13]
for pid,k in names.items():
    row=db.execute('select * from product_models where id=?',(pid,)).fetchone()
    assert row['state_event_id']==load(k+'-published')['receipt']['publication']['event_id']
    assert '一律免费' not in json.dumps(json.loads(row['config_json']),ensure_ascii=False)
    assert row['code']=='CQ-07A'
    prev=None
    for e in [x for x in events if x['shop']==k]:
        assert e['previous']==prev
        prev=e['event']
with zipfile.ZipFile(lab/'offline.zip') as z:
    index=z.read('index.html').decode()
    bundle=json.loads(z.read('data.json'))
    assert bundle==json.loads(z.read('manifest.json'))
    raw=json.dumps(bundle,ensure_ascii=False)
    assert 'pub_f0944b87846a4185' in raw and 'private-sources' not in raw
    assert all(n not in raw for n in ['support_proof','access_token','原生说明书.pdf','补充依据.txt','一律免费'])
    assert all(t['title'] in index for t in load('owner-public2')['directory']['targets'])
    dest=lab/'escape'
    for n in z.namelist():
        dst=(dest/n).resolve()
        assert dst.is_relative_to(dest.resolve())
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes(z.read(n))
    offline=dict(files=z.namelist(),contains_all_four_titles=True,remote_media_path='/media/' in raw,export_fields=list(bundle),has_private_sources=False)
with zipfile.ZipFile(lab/'bulk.zip') as z:
    bulk=z.namelist()
    assert len(bulk)==1 and b'<svg' in z.read(bulk[0])
assert b'<svg' in (lab/'label.svg').read_bytes()
with (lab/'finance.csv').open(encoding='utf-8-sig') as f:
    sheet=list(csv.reader(f))
assert len(sheet)==1 and len(sheet[0])==16
size=struct.unpack('>II',(lab/'label.png').read_bytes()[16:24])
verified=0
for line in (out/'source.sha256').read_text(encoding='utf-8-sig').splitlines():
    digest,fn=line.split('  ',1)
    src=lab/'regression/lab/extra'/fn
    assert hashlib.sha256(src.read_bytes()).hexdigest()==digest.lower(),fn
    verified+=1
facts=dict(baseline='22f7ee4',source_count=verified,db_checks='ok',tables=tables,ledger=events,offline=offline,bulk=bulk,png=size,csv_columns=sheet[0],csv_rows=len(sheet)-1)
(out/'facts.json').write_text(json.dumps(facts,ensure_ascii=False,indent=2),encoding='utf8')
print(verified,tables,[(e['shop'],e['action'],e['checks']) for e in events],size)
