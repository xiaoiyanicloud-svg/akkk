"""从空库重走最终构建包。每次运行独立目录。只使用回环 API、合成素材和浏览器。
默认跑全套。可通过 --name 指定同级新目录。--resume 只从上个成功脚本之后继续。
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse, httpx, json, os, re, secrets, shutil, subprocess, sys, time

out=Path(__file__).resolve().parent
repo=out.parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--name',default='release-replay')
parser.add_argument('--resume',action='store_true')
parser.add_argument('--session',choices=('participant','check'),help='单独开一间空店，或无头自检复核入口')
opt=parser.parse_args()
if opt.session:
    if opt.resume or opt.name!='release-replay':
        parser.error('手动复核必须使用全新的独立目录')
    opt.name='release-replay-review'+secrets.token_hex(6)
assert re.fullmatch('release-replay(-[a-z0-9]+)?',opt.name)
run=out/'lab'/opt.name
trial=out/'lab/trial'
assert run.resolve().parent==(out/'lab').resolve()
if opt.resume:
    assert (run/'lab/local.json').exists()
else:
    run.mkdir()
    fixtures=run/'lab/files'
    fixtures.mkdir(parents=True)
    for line in (out/'samples.sha256').read_text(encoding='utf-8-sig').splitlines():
        expected,filename=line.split('  ',1)
        sample=out/'samples'/filename
        assert sample.resolve().parent==(out/'samples').resolve()
        assert sha256(sample.read_bytes()).hexdigest()==expected.lower()
        if filename=='synthetic.mp4':continue
        shutil.copyfile(sample,fixtures/filename)
    assert len(list(fixtures.iterdir()))==21
timeline=run/'completed.log'
done=timeline.read_text(encoding='utf8').splitlines() if timeline.exists() else []
for name in list(os.environ):
    if re.search('API_KEY|SECRET|TOKEN|DATABASE_URL|SUPERADMIN|PYTHONPATH|HTTP_PROXY|HTTPS_PROXY|ALL_PROXY|^LLM_|^LING_|^OPS_|^EXTRACTION_PRICES|^VITE_|GUIDE_RELEASE_MODE|LOAD_DEMO_DATA',name,re.I):
        os.environ.pop(name)
os.environ.update(PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',NO_PROXY='127.0.0.1,localhost',
    HTTP_PROXY='http://127.0.0.1:1',HTTPS_PROXY='http://127.0.0.1:1',
    NODE_PATH=str(repo/'output/commercial-20261228/lab/node_modules'))
def digest(path):
    return sha256(path.read_bytes()).hexdigest()
for row in (out/'source.sha256').read_text(encoding='utf-8-sig').splitlines():
    h,fn=row.split('  ',1)
    assert h.lower()==digest(trial/fn)==digest(repo/fn),fn
    if fn.startswith('backend/'):
        dest=run/'lab/trial'/fn
        if not opt.resume:
            dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(trial/fn,dest)
        assert digest(dest)==h.lower()
for app in ['admin','frontend']:
    for task in ['types','build']:
        assert (out/f'{app}-{task}.log').read_text(encoding='utf-8-sig').strip().endswith('exit=0')
    assert (trial/app/'dist/index.html').exists()
dist={str(path.relative_to(trial).as_posix()):digest(path) for app in ['admin','frontend']
      for path in (trial/app/'dist').rglob('*') if path.is_file()}
dist['source.sha256']=digest(out/'source.sha256')
if opt.resume:assert json.loads((run/'dist.json').read_text(encoding='utf8'))==dist
else:(run/'dist.json').write_text(json.dumps(dist,indent=1),encoding='utf8')

for file in [*out.glob('*.cjs'),out/'unpack.py',out/'ledger.py',out/'facts.py']:
    shutil.copyfile(file,run/file.name)
flag='stop-'+secrets.token_hex(5)
text=(out/'serve.py').read_text(encoding='utf8')
text=text[:text.index('            # 验收副本')]+text[text.index('            children.append(subprocess.Popen'): ]
text=text.replace("'--config',vc.name","'preview'").replace('cwd=root/app','cwd=home.parents[1]/"lab/trial"/app')
text=text.replace("lab/'stop'","lab/"+repr(flag))
assert "'preview'" in text and 'home.parents[1]/"lab/trial"/app' in text
(run/'serve.py').write_text(text,encoding='utf8')
steps="""bootstrap.owner draft.owner intake.intake publish.owner manual.manual amazon.amazon first.natural first.revise
delivery.revise offline.revise sections.revise rerelease.revise package.revise offline.revise package.amazon offline.amazon
paging.intake resume.intake staff.revise compare.revise contact.revise cancel.labcase buyer.revise stale.revise
package.stopped offline.stopped reactivate.revise pause.manual more.intake layout.intake measure.intake older.labcase
boxing.boxing reclosed.revise ledger.read""".split()
assert steps[:len(done)]==done
def gate(step):
    return 'disabled' if step.split('.')[0] in ['bootstrap','draft','intake','reclosed','ledger'] else 'local'
def write_mode(v):
    (run/'lab/mode').write_text(v,encoding='ascii')
def ready():
    with httpx.Client(trust_env=False,timeout=2) as client:
        for _ in range(220):
            if server.poll() is not None:raise RuntimeError('本机服务提前退出')
            try:
                if all(client.get('http://127.0.0.1:'+addr).status_code==200
                       for addr in ['18629/api/h5/models','15629/login','15630/demo']):return
            except httpx.HTTPError:pass
            time.sleep(.25)
    raise RuntimeError('未能启动独立服务')
def call(log,*args):
    with log.open('ab') as fp:
        code=subprocess.run(args,stdout=fp,stderr=subprocess.STDOUT,cwd=run,timeout=360).returncode
    if code:raise RuntimeError(f'演练未通过，核对 {log.name}，退出码 {code}')
def run_all():
    global server
    if done==steps:return
    mode=gate(steps[len(done)])
    write_mode(mode)
    with (run/'lab/service.log').open('a') as fp:
        server=subprocess.Popen([sys.executable,'-B','-u',run/'serve.py'],cwd=run,stdout=fp,stderr=subprocess.STDOUT)
        try:
            ready()
            for no,step in enumerate(steps[len(done):],start=len(done)+1):
                if mode!=gate(step):
                    mode=gate(step)
                    write_mode(mode)
                    time.sleep(2.5)
                    ready()
                print('TEST',no,step,mode,flush=True)
                log=run/'lab'/f'{no:02}-{step}.log'
                mode_id,who=step.split('.')
                if mode_id=='ledger':
                    call(log,sys.executable,'-B','ledger.py')
                else:
                    if mode_id=='offline':
                        name='offline'+str(1+done.count(step)) if who=='revise' else who
                        call(log,sys.executable,'-B','unpack.py',name)
                    call(log,'node','browser.cjs',mode_id,who)
                with timeline.open('a',encoding='utf8') as history:history.write(step+'\n')
                done.append(step)
                print('PASS',no,step,flush=True)
        finally:
            (run/'lab'/flag).touch()
            server.wait(40)

def review_session():
    """参与人只使用空店负责人的临时会话。未传 --session 时仍执行原 35 段验收。"""
    global server
    import socket
    if not __debug__:
        raise RuntimeError('该脚本需要启用断言')
    for port in (18629,15629,15630):
        with socket.socket() as sock:sock.bind(('127.0.0.1',port))
    assert not (run/'lab/local.json').exists() and not (run/'lab/trial/backend/.env').exists()
    assert dist==json.loads((out/'bundle-hashes.json').read_text(encoding='utf8'))
    (run/'lab/review-session').touch()
    materials=run/'练习资料'
    for folder,src,dst in [
        ('甲','自然随箱说明.docx','随箱说明.docx'),('甲','损坏.png','资料附图.png'),
        ('甲','整机.png','产品图.png'),('乙','四项原文.txt','产品说明.txt'),
        ('乙','整机.png','产品图.png'),('丙','新版包装.txt','包装变更通知.txt'),
        ('丙','机型补充.txt','另一款补充说明.txt'),
    ]:
        (materials/folder).mkdir(exist_ok=True,parents=True)
        shutil.copyfile(fixtures/src,materials/folder/dst)
    write_mode('disabled')
    print('只限本机合成演练。请勿上传真实文件、客户数据或外部凭据。',flush=True)
    print('练习资料',materials,flush=True)
    with (run/'lab/service.log').open('a') as fp:
        server=subprocess.Popen([sys.executable,'-B','-u',run/'serve.py'],cwd=run,
                                stdout=fp,stderr=subprocess.STDOUT)
        try:
            ready()
            call(run/'lab/open.log','node','browser.cjs','review-open','natural')
            print('PASS 独立新店无产品，初始未开启新版签发，运营会话已关闭')
            write_mode('local')
            time.sleep(2.5)
            ready()
            print('本机已临时开启合成签发。关闭商家主标签即停止，不会对外发布。',flush=True)
            with (run/'lab/window.log').open('ab') as window:
                subprocess.run(['node','review-session.cjs',opt.session],cwd=run,stdout=window,
                               stderr=subprocess.STDOUT,check=True,timeout=120 if opt.session=='check' else None)
            if opt.session=='check':
                call(run/'lab/first.log','node','browser.cjs','first','natural')
                print('PASS 复核会话进入空店，三份混传保留两件、拒绝坏图，独立浏览器另行完成普通 Word 建稿和同码回读')
        finally:
            write_mode('disabled')
            (run/'lab'/flag).touch()
            server.wait(40)
    for port in (18629,15629,15630):
        with socket.socket() as sock:sock.bind(('127.0.0.1',port))
    print('PASS 三个回环端口均已释放。私有资料和回执仅保留在本机隔离目录。')

if opt.session:
    review_session()
    raise SystemExit(0)
run_all()
sys.path.insert(0,str(run))
import facts
assert facts.out==run
def rows(name):
    return [json.loads(line) for line in (run/(name+'.jsonl')).read_text(encoding='utf8').splitlines()]
views=rows('viewports')
events=rows('observations')
requests=rows('requests')
assert not [r for r in events if r['step']=='pageerror']
assert not [r for r in requests if r['status']>=500]
assert not [r for r in views if r['outer']>r['width'] or r['clipped']]
assert done==steps
evidence=dict(source=dist['source.sha256'],bundles=len(dist)-1,steps=done,viewports=len(views),
   captures=len(list((run/'screens').glob('*.png'))),responses=Counter(r['status'] for r in requests),
   **facts.check_db(),**facts.check_artifacts())
(out/'replay-summary.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf8')
for name in ['requests','viewports']:
    shutil.copyfile(run/(name+'.jsonl'),out/('replay-'+name+'.jsonl'))
print('PASS 8 家合成店、全新数据目录、两端构建包、门禁恢复、库和归档反查。',len(views),len(requests))
