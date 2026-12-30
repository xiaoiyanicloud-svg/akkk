"""合并模板级记录。一个方法和路径模板只计算一次。"""
from pathlib import Path
from collections import defaultdict,Counter
import re,json
base=Path(__file__).resolve().parent
def read(f):return (base/f).read_text(encoding='utf-8-sig')
def lines(f):return [json.loads(s) for s in read(f+'.jsonl').splitlines() if s.strip()]
routes=json.loads(read('endpoints.json'))
assert len(routes)==len({v['route'] for v in routes})==119
printed={}
for v in routes:
    v.update(rx=re.compile(v['regex']),codes=Counter(),test=set(),browser=set(),probe=set(),broader=set())
    printed[v['route']]=v
tests=[s for s in read('collect.log').splitlines() if '::test_' in s]
assert len(tests)>=138
key={s:f'T{n:03d}' for n,s in enumerate(tests,1)}
for test,route,code in lines('test-routes'):
    row=printed[route]
    row['codes'][code]+=1
    if 200<=code<400:row['test'].add(key[test])
    row['codes'][('test',code)]+=1
for route,code,n in lines('probes'):
    row=printed[route]
    row['codes'][code]+=1
    if 200<=code<400:row['probe'].add(n)
extras=sorted(x.stem for x in base.glob('ui-more*.jsonl') if not x.stem.endswith('before'))
for source,field in [('requests','browser'),('replay-requests','browser'),('compat-routes','browser'),('supplement','broader')]+[(n,'broader') for n in extras]:
    if not (base/(source+'.jsonl')).exists():continue
    for item in lines(source):
        m,p,c=item['method'],item['path'],item['status']
        row=next((r for r in routes if r['route'].split(' ')[0]==m and r['rx'].fullmatch(p)),None)
        if not row:continue
        row['codes'][c]+=1
        if 200<=c<400:row[field].add(item['mode'])
def pos(r):return any(isinstance(c,int) and 200<=c<400 for c in r['codes'])
def neg(r):return any(isinstance(c,int) and 400<=c<500 for c in r['codes'])
def viewed(r):return bool(r['browser']|r['broader'])
def suite(r):return any(isinstance(c,tuple) for c in r['codes'])
counts={n:sum(f(r) for r in routes) for n,f in dict(positive=pos,negative=neg,viewed=viewed,suite=suite,suite_pos=lambda r:bool(r['test']),main_ui=lambda r:bool(r['browser'])).items()}
assert counts['positive']==119, [r['route'] for r in routes if not pos(r)]
print(counts)
print('suite misses',[r['route'] for r in routes if not r['test']])
s=['# 商家从零发布 · 119 条路由实测索引','',
'以 [本轮源码清单](source.sha256) 固定整改后代码。以 7 个业务路由模块实际注册的 HTTP 方法和路径模板为分母，含健康检查、短链、运营页面与脚本。不含 SQLAdmin 挂载、OpenAPI、静态挂载、代理规则和浏览器路由。测试名称中的历史表数表示当时的检查阶段。',
'',f"完整套件触达 {counts['suite']} 条，{counts['suite_pos']} 条得到过 2xx 或 3xx。合并补测后 119 条均有成功响应，其中 {counts['viewed']} 条有浏览器成功响应记录，{counts['main_ui']} 条来自从零建店主线及其变体，{counts['negative']} 条也出现过 4xx。状态码集合仅用于定位。HTTP 200 仍可能是拒答、空数据或错误业务结果。HTTP 4xx 既包括预期拦截，也包括商家遇到的阻碍。详见[功能矩阵](functional-matrix.md)和[仅接口验证的范围](api-only.md)。",'',
'「界面」为从空店起步及兼容旧版的脚本名，「补充」为独立合成数据浏览器用例的脚本名，「核对」为单独测试。测试号对应末尾索引。界面、核对和测试号只列产生过成功响应的来源。每条只保留最多 3 个测试号和 4 个界面脚本名，全部状态及测试名可在 [TestClient 明细](test-routes.jsonl)、[浏览器明细](requests.jsonl)、[空库构建包重跑](replay-requests.jsonl)、[构建包兼容复测](compat-routes.jsonl)、[补充浏览器](supplement.jsonl)、[扩展场景](README.md)、[核对明细](probes.jsonl) 查阅。源码行号为本轮验收位置。','',
'| 模块 | 路由 | 成功响应 | 浏览器 | 也见到 4xx |','|---|---:|---:|---:|---:|']
groups=defaultdict(list)
for row in routes:groups[row['source']].append(row)
for file,rs in groups.items():
    s.append('| '+file+' | '+' | '.join(str(n) for n in [len(rs),sum(map(pos,rs)),sum(map(viewed,rs)),sum(map(neg,rs))])+' |')
def names(seq,k=4):
    return '、'.join(sorted(seq)[:k]) + (' 等' if len(seq)>k else '') or '—'
for file,rs in groups.items():
    s+=['','## '+file,'','| 方法和模板 | 已见状态 | 界面 | 补充 | 测试 | 核对 |','|---|---|---|---|---|---|']
    for r in rs:
        codes='/'.join(str(c) for c in sorted(c for c in r['codes'] if isinstance(c,int)))
        note='—' if r['test'] else names(r['probe'],2)
        s.append('| '+' | '.join([f"[`{r['route']}`](../../backend/{file}#L{r['line']})",codes,names(r['browser']),names(r['broader']),names(r['test'],3),note])+' |')
s+=['','## '+str(len(tests))+' 项测试定位','', '编号按 [原始收集顺序](collect.log) 固定。测试通过情况见 [suite.log](suite.log)，旁听轮见 [routes.log](routes.log)，同一测试不叠加计算。','']
for test,ordinal in key.items():
    src,fn=test.split('::',1)
    s.append(f"- {ordinal} · [`{fn}`](../../backend/{src})")
(base/'coverage.md').write_text('\n'.join(s).replace('`',chr(96))+'\n',encoding='utf8')
(base/'route-counts.json').write_text(json.dumps(counts,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
