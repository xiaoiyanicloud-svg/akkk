"""核查交付索引、样本、哈希、路由触达及合成凭据排除。只读，不运行服务。"""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from urllib.parse import unquote
import json, re, sys

here=Path(__file__).resolve().parent
root=here.parents[1]
before=here.with_name('merchant-audit-20261229')
quick='--draft' in sys.argv
def read(f):return f.read_text(encoding='utf-8-sig', errors='replace')
def info(stem):return json.loads(read(here/(stem+'.json')))
def digest(path):return sha256(path.read_bytes()).hexdigest()
for manifest,base in [('source.sha256',root),('samples.sha256',here/'samples')]:
    lines=read(here/manifest).splitlines()
    for line in lines:
        expected,name=line.split('  ',1)
        path=base/name
        assert path.resolve().is_relative_to(base) and digest(path)==expected.lower(),name
    assert len(lines)==(242 if base==root else 22)
    print('PASS',manifest,len(lines))
count=0
errors=[]
plan=root/'docs/merchant-zero-to-release-plan-20261229.md'
files=[*before.glob('*.md'),*here.glob('*.md'),plan]
for f in files:
    for dest in re.findall(r'\]\(([^)\n]+)\)',read(f)):
        if dest.startswith(('http:','https:','#','mailto:')):continue
        path=(f.parent/unquote(dest.split('#')[0])).resolve()
        if not path.exists() or not path.is_relative_to(root) or 'lab' in path.parts:
            errors.append((f.name,dest[:96]))
            continue
        if '#L' in dest and dest.split('#L')[-1].isdigit():
            if int(dest.split('#L')[-1]) > len(read(path).splitlines()):errors.append((f.name,'行号越界',dest))
        count+=1
if errors:print('待查链接',len(errors),errors[:15])
else:print('PASS 本地文档',len(files),'有效链接',count)
assert quick or not errors
# 不打印任何凭据。仅从本任务隔离目录提取已生成的测试值，检查是否误写到公开文本。
secrets=set()
for base in (before,here):
    for cfg in [base/'lab/local.json',*base.glob('lab/release-replay*/lab/local.json')]:
        if not cfg.exists():continue
        values=json.loads(read(cfg))
        for name in ('pwd','seller','cs','key'):
            item=values.get(name)
            if isinstance(item,str) and len(item)>=10:secrets.add(item)
    for cfg in base.glob('lab/pg-*/private/*.env'):
        for line in read(cfg).splitlines():
            key,_,value=line.partition('=')
            if re.search('PASSWORD|SECRET|_PASS$',key) and len(value.strip())>=12:
                secrets.add(value.strip())
banned=re.compile(r'eyJ[\w-]{15,}\.[\w-]{12,}\.[\w-]{20,}|Bearer [A-Za-z0-9_.-]{35,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----|"(?:access_token|support_proof|claim_receipt)"\s*:\s*"[A-Za-z0-9_.-]{24,}"')
seen=0
for base in (before,here):
    for f in base.iterdir():
        if f.is_dir():
            assert f.name in {'lab','__pycache__','samples','screens','results','details'},f.name
            continue
        assert f.suffix not in {'.db','.sqlite','.key','.env','.pem','.dump','.bak','.zip'}
        if f.name in {'verify-report.log','report-draft.log'}:continue
        data=read(f)
        assert not banned.search(data),f.name
        assert not any(k in data for k in secrets),f.name
        seen+=1
print('PASS 两份报告公开顶层文本',seen,'未命中本轮测试密钥或凭据特征')
if quick:sys.exit()
assert all(read(here/(n+'.log')).strip().endswith('exit=0') for n in ['admin-build','frontend-build','admin-types','frontend-types','suite','collect'])
for label in ['suite','routes']:assert '155 passed' in read(here/(label+'.log'))
previous=[l for l in read(here/'prior-collect.log').splitlines() if '::test_' in l]
tests=[l for l in read(here/'collect.log').splitlines() if '::test_' in l]
assert len(tests)==155 and len(previous)==151 and tests[:151]==previous
assert len({row['route'] for row in info('endpoints')})==119
routes=info('route-counts')
assert routes['positive']==119 and routes['viewed']==115
assert len([l for l in read(here/'coverage.md').splitlines() if l.startswith('| [`') and all(s.strip()=='—' for s in l.split('|')[3:5])])==4
print('PASS 基线 151 项顺序不变，新增 4 项，接口',routes)
assert tests[-1].endswith('::test_workspace_batched_status_counts_and_one_broken_guide')
bundle=info('bundle-hashes')
assert bundle.pop('source.sha256')==digest(here/'source.sha256')
assert bundle=={p.relative_to(here/'lab/trial').as_posix():digest(p)
                for app in ('admin','frontend') for p in (here/'lab/trial'/app/'dist').rglob('*') if p.is_file()}
review=read(here/'review-store.log')
assert all(s in review for s in ('初始未开启新版签发','三份混传保留两件','同码回读','三个回环端口均已释放'))
assert all((here/file).is_file() for file in ('participant.md','observer.md','review-store.ps1','review-session.cjs','review-open.cjs'))
print('PASS 手动复核工具无头自检，构建物',len(bundle),'件与复测一致')
cost_old=info('workspace-before')
cost_new=info('workspace-after')
assert cost_old['source']==digest(here/'entries-source.sha256') and cost_new['source']==digest(here/'source.sha256')
assert cost_old['stores']==cost_new['stores'] and len(cost_new['stores'])==8
assert [m['response'] for m in cost_old['measurements']]==[m['response'] for m in cost_new['measurements']]
assert [(m['models'],m['scans']) for m in cost_new['measurements']]==[(1,0),(5,0),(20,0),(20,100000)]
assert [m['queries'] for m in cost_old['measurements']]==[7,19,63,63]
assert [m['queries'] for m in cost_new['measurements']]==[4,4,4,4]
assert cost_new['measurements'][-1]['peak_bytes']*5<cost_old['measurements'][-1]['peak_bytes']
print('PASS 工作台 8 家、4 组完整响应摘要一致，20 款十万条扫码查询 63 → 4')
summary=info('replay-summary')
assert len(summary['steps'])==35 and summary['source']==digest(here/'source.sha256')
assert len(summary['tables'])==18 and summary['integrity']=='ok'
assert summary['linked_human_checks']==77 and len(summary['ledger'])==11
assert Counter(row['action'] for row in summary['ledger'])==dict(publish=9,suspend=2)
assert summary['active_guides']==6 and summary['distinct_primary_entries']==7
screens=info('screen-counts')
extra=info('extension-counts')
assert screens['screens']==792 and extra['screens']==79
assert len(read(here/'replay-viewports.jsonl').splitlines())==summary['viewports']==709
req=[json.loads(x) for x in read(here/'replay-requests.jsonl').splitlines()]
assert len(req)==sum(summary['responses'].values()) and all(item['status']<500 for item in req)
assert '79 张全解码' in read(here/'gallery-check.log')
print('PASS 空库',len(req),'次响应，页面宽度',summary['viewports'],'次，图册',screens['screens'],extra['screens'])
runs=sorted(f for f in here.glob('ui-more*.jsonl') if not f.stem.endswith('before'))
nr=0
for f in runs:
    rows=[json.loads(r) for r in read(f).splitlines()]
    nr+=len(rows)
    assert rows and max(item['status'] for item in rows)<500,f.name
    assert 'PASS '+str(len(rows))+' browser requests' in read(f.with_suffix('.log')),f.name
assert len(runs)==15
assert '外发 0' in read(here/'ui-morereport.log')
print('PASS 扩展浏览器脚本',len(runs),'组',nr,'次响应')
pg={k:read(here/f'pg-scale-{k}.log') for k in ['prepare','events','archive','stop']}
for k,v in pg.items():assert 'Traceback' not in v and 'PASS ' in v,k
assert 'protected protocol 422' in pg['prepare']
assert 'admin/other 404' in pg['events'] and 'single event' in pg['events']
assert '两个入口经过 302' in read(here/'pg-scale-channels.log')
assert '两个入口经过 302' in pg['archive']
for scale in [read(here/'pg-scale-workspace.log'),pg['archive']]:
    assert '50003' in scale and '已回滚临时店' in scale
print('PASS PG 原合成库及还原库的工作台统计和回滚')
assert '18/18' in pg['archive'] and pg['archive'].count('已校验文件数 71')>=2
assert '无运行中服务' in pg['stop']
print('PASS PG 新协议禁写、并发单次生效、异库异卷恢复、临时环境停机')
