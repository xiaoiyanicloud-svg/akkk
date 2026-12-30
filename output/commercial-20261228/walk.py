from pathlib import Path
import subprocess as proc, os, time, sys, socket
home = Path(__file__).resolve().parent
lab = home/'lab'
assert Path.cwd()==lab
assert os.getenv('AKKK_DEV_API_TARGET')=='http://127.0.0.1:18248'
os.environ['VITE_H5_BASE_URL']='http://127.0.0.1:15293'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
os.environ['GUIDE_RELEASE_MODE']='local'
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
    resume = sys.argv[1]=='again'
    if resume:sys.argv.pop(1)
    serve(18248,lab/'backend',[sys.executable,'-u',str(home/('resume.py' if resume else 'server.py'))])
    for site,port in [('frontend',15293),('admin',15294)]:
        serve(port,lab/site,['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',str(port),'--strictPort'])
    proc.run([sys.executable,'-u','../http_l4.py',*(['verify-water'] if resume else ['T8','L2','M4','lookup','water','verify-water'])],check=True)
    from concurrent.futures import ThreadPoolExecutor
    failures=[]
    def run_browser(pair):
        checked=proc.run(['node','../journey.cjs',*pair.split('/')],stdout=proc.PIPE,
                         stderr=proc.STDOUT,encoding='utf8',errors='replace',timeout=240)
        return pair,checked.returncode,checked.stdout
    for group in sys.argv[1:]:
        # 同组只用互不依赖的会话，写入同一版本的测试串行。
        print('GROUP',group,flush=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            for pair,rc,log in pool.map(run_browser,group.split('+')):
                print('TEST',pair,flush=True)
                print(log,flush=True)
                if rc: failures.append(pair)
    assert not failures,failures
finally:
    for child in children:
        if child.poll() is None: child.terminate()
        child.wait(timeout=10)
