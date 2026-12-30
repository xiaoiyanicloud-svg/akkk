"""在新副本中旁听 TestClient 调用。只保留路由模板、响应码与测试名。"""
import os, sys, shutil, json, inspect, importlib, hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
top=here.parents[1]
base=here/'lab'/'routes-scale'
if base.exists():raise RuntimeError('请在空目录中执行')
for row in (here/'source.sha256').read_text(encoding='utf-8-sig').splitlines():
    digest,file=row.split('  ',1)
    if file.split('/')[0] not in ('backend','deploy','scripts'):continue
    dest=base/file
    dest.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(top/file,dest)
    assert hashlib.sha256(dest.read_bytes()).hexdigest()==digest.lower()
os.chdir(base/'backend')
sys.path.insert(0,str(Path.cwd()))
os.environ['PATH']=str(Path(sys.executable).parent)+os.pathsep+os.environ['PATH']
for k in list(os.environ):
    if any(n in k.upper() for n in ('_KEY','SECRET','DATABASE_URL','TOKEN','GEMINI','DASHSCOPE','LLM_','OPS_','SUPERADMIN','GUIDE_RELEASE_MODE','LOAD_DEMO_DATA','EXTRACTION_PRICES')):del os.environ[k]
os.environ.update(HTTP_PROXY='http://127.0.0.1:1',HTTPS_PROXY='http://127.0.0.1:1',NO_PROXY='127.0.0.1,localhost')
import pytest,httpx
# 同一轮旁听只保留当前运行，避免和历史测试号叠加。
(here/'test-routes.jsonl').write_text('',encoding='utf-8')
class Listener:
    def pytest_collection_finish(self,session):
        routes=[]
        for s in sorted(Path('app/api').rglob('*routes.py')):
            mod=importlib.import_module('.'.join(s.with_suffix('').parts))
            for r in mod.router.routes:
                for m in r.methods:
                    name=m+' '+r.path
                    routes.append((name,m,r.path_regex,s.as_posix(),inspect.getsourcelines(r.endpoint)[1]))
        assert len(routes)>=110
        (here/'endpoints.json').write_text(json.dumps([dict(route=n,regex=rx.pattern,source=s,line=i) for n,m,rx,s,i in routes],indent=1))
        call=httpx.Client.send
        def record(client,request,*args,**kwargs):
            response=call(client,request,*args,**kwargs)
            test=os.environ.get('PYTEST_CURRENT_TEST','').split(' ')[0]
            for n,m,rx,s,i in routes:
                if m==request.method and rx.fullmatch(request.url.path):
                    with (here/'test-routes.jsonl').open('a',encoding='utf-8') as f:
                        f.write(json.dumps([test,n,response.status_code])+'\n')
                    break
            return response
        httpx.Client.send=record
sys.exit(pytest.main(['-q','--assert=plain','--tb=short'], plugins=[Listener()]))
