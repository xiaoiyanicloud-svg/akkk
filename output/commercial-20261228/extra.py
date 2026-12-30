from pathlib import Path
import subprocess as proc, os, time, sys, socket
home = Path(__file__).resolve().parent
lab = home/'lab'/'extra'
assert Path.cwd()==lab.parent
assert os.getenv('AKKK_DEV_API_TARGET')=='http://127.0.0.1:18248'
os.environ.update(AKKK_DEV_API_TARGET='http://127.0.0.1:18249',VITE_H5_BASE_URL='http://127.0.0.1:15295',PUBLIC_BASE_URL='http://127.0.0.1:15295',ENTRY_SHORT_BASE_URL='http://127.0.0.1:15295/g',ADMIN_BASE_URL='http://127.0.0.1:15296')
os.environ['PYTHONDONTWRITEBYTECODE']='1'
os.environ['LAB_TEST_PY']=sys.executable
children=[]
def serve(port, cwd, args):
    with socket.socket() as s: s.bind(('127.0.0.1',port))
    child=proc.Popen(args,cwd=cwd,stdout=open(home/f'server-{port}.log','w'),stderr=proc.STDOUT)
    children.append(child)
    for _ in range(180):
        if child.poll() is not None: raise RuntimeError(port)
        try:
            socket.create_connection(('127.0.0.1',port),timeout=.3).close()
            return
        except OSError:time.sleep(.25)
    raise TimeoutError(port)
try:
    (home/'actual').mkdir(exist_ok=True)
    serve(18249,lab/'backend',[sys.executable,'-u',str(home/'legacy.py')])
    for site,port in [('frontend',15295),('admin',15296)]:
        serve(port,lab/site,['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',str(port),'--strictPort'])
    from concurrent.futures import ThreadPoolExecutor
    def check(case):
        rc=proc.run(['node','../'+case+'.cjs','all'],stdout=proc.PIPE,stderr=proc.STDOUT,encoding='utf-8',errors='replace',timeout=270)
        print(case,rc.returncode,rc.stdout,flush=True)
        return rc.returncode
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(check,sys.argv[1:]))
    assert not any(results),results
    if 'lookup' in sys.argv[1:]:
        proc.run(['node','../lookup.cjs','revoke'],timeout=130,check=True)
finally:
    for child in children:
        if child.poll() is None: child.terminate()
        child.wait(timeout=10)
