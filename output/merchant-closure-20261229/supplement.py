"""抽取独立副本执行的成功断言、用例名和路由记录，排除会话和原始应答。"""
import json,re
from pathlib import Path
base=Path(__file__).resolve().parent
main=base/'lab/verified-scale'
def read(f):return f.read_text(encoding='utf-8-sig').splitlines()
def write(f,rows):f.write_text('\n'.join(rows)+'\n',encoding='utf8')
logs=read(main/'main.log')
legacy=read(base/'lab/regression-scale/extra.log')
assert 'exit=0' in logs and 'exit=0' in legacy and sum(line.startswith('TEST ') for line in logs)==31
s=['当前代码独立回归，分离缓存，完整日志中只摘录用例顺序与断言。']
s.extend(x for x in logs if x.startswith(('TEST ','GROUP ','PASS ','exit=')))
s+=['','默认模式补测，截取核销、适配与撤权的结果。']
s.extend(x for x in legacy if x.startswith(('C11','C12','PASS ','基线','撤权','另一登录','客服答复','exit=')))
write(base/'browser-results.log',s)
res=[]
for f in sorted(main.glob('*-requests.jsonl')):
    for row in read(f):
        d=json.loads(row)
        d['path']=re.sub(r'(/receipts?/)[^/]+',r'\1*',d['path'])
        d['mode']=f.name.split('-')[0]
        res.append(json.dumps({k:d[k] for k in ('role','mode','method','path','status')},ensure_ascii=False))
write(base/'supplement.jsonl',res)
print('PASS 31 + 2 supplemental suites',len(res))
