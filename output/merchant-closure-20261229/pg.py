"""复用仓库的 Docker 合成验收，重定向独立目录和端口，镜像只用现有依赖。"""
from pathlib import Path
import sys,hashlib,subprocess,os
out=Path(__file__).resolve().parent
root=out.parents[1]
pg=out/'lab'/'pg-scale'
src=root/'deploy'/'acceptance'
pg.mkdir(exist_ok=True)
def adapt(name):
    text=(src/name).read_text(encoding='utf8')
    text=text.replace('output/environment-20261228','output/'+pg.relative_to(root/'output').as_posix()).replace('18443','19630')
    if name.endswith('.py'):
        text=text.replace('Path(__file__).resolve().parents[2]',repr(root))
        text=text.replace('WindowsPath(', 'Path(').replace('out.parent/"platform-l-20261228','root/"output/platform-l-20261228')
    return text
def call(*args,**kw):subprocess.run(args,check=True,**kw)
os.environ['PYTHONUTF8']='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
for action in sys.argv[1:]:
    if action=='prepare':
        if (pg/'compose.yaml').exists():raise RuntimeError('使用全新的演练目录')
        for name in ('prepare.py','verify.py','events.py','race.py','media.py'):
            (pg/name).write_text(adapt(name),encoding='utf8')
        call(sys.executable,pg/'prepare.py',stderr=subprocess.DEVNULL)
        verified=0
        for line in (out/'source.sha256').read_text(encoding='utf-8-sig').splitlines():
            digest,filename=line.split('  ',1)
            if filename.startswith('backend/app/'):
                copy=pg/'lab'/filename
            elif filename.startswith(('frontend/','admin/','shared/')):
                copy=out/'lab'/'trial'/filename
            elif filename in ('deploy/nginx.conf','deploy/acceptance/media.py','deploy/acceptance/verify.py'):
                copy=root/filename
            elif filename=='deploy/postgres_schema.sql':
                copy=pg/'lab'/'schema.sql'
            else:
                continue
            assert hashlib.sha256(copy.read_bytes()).hexdigest().upper()==digest, filename
            verified+=1
        print('PASS 已核对本轮运行源码',verified,flush=True)
        text=adapt('compose.yaml').replace('../../'+pg.relative_to(root).as_posix(),'.')
        text=text.replace('akkk-r03-local','akkk-r03-media')
        text=text.replace('volumes: [scratch_data:/app/data]','volumes: [scratch_data:/app/data, "./lab/backend/app:/app/app:ro"]')
        text=text.replace('      - type: volume','      - ./lab/backend/app:/app/app:ro\n      - type: volume')
        (pg/'compose.yaml').write_text(text,encoding='utf8')
        for app in ('admin','frontend'):
            base=out/'lab/trial'/app
            env={k:v for k,v in os.environ.items() if not k.startswith('VITE_')}
            env.update(VITE_ADMIN_BASE_URL='https://admin.localhost:19630',VITE_H5_BASE_URL='https://app.localhost:19630')
            call('node','node_modules/vite/bin/vite.js','build','--outDir',pg/'lab'/app/'dist',cwd=base,env=env,stdout=(pg/(app+'.log')).open('wb'))
        print('PASS 独立合成配置，TLS、静态站与当前后端代码就绪',flush=True)
    else:
        cmd=['docker','compose','--env-file',str(pg/'private'/'compose.env'),'-p','akkk_closure_1229scale','-f',str(pg/'compose.yaml')]
        if action=='start':
            call(*cmd,'up','-d','--no-build','--pull','never','--wait','pgcheck','api','proxy')
            call(*cmd,'exec','-T','proxy','nginx','-t')
        elif action=='stop':
            call(*cmd,'--profile','restore','stop')
            assert not subprocess.check_output([*cmd,'--profile','restore','ps','--status','running','-q']).strip()
            print('PASS 专用项目已停，无运行中服务')
        elif action=='archive':
            (pg/'restore.yaml').write_text(adapt('restore.yaml').replace('../../'+pg.relative_to(root).as_posix(),'.'),encoding='utf8')
            call(*cmd,'stop','proxy','api')
            call(*cmd,'cp',str(src/'archive.sh'),'pgcheck:/tmp/acceptance.sh')
            call(*cmd,'exec','-T','pgcheck','sh','/tmp/acceptance.sh')
            call(*cmd,'cp','pgcheck:/var/lib/postgresql/acceptance-backup',str(pg/'private'/'archive'))
            call(*cmd,'--profile','restore','run','--rm','--no-deps','--pull','never','snapshot')
        elif action=='recovery':
            rec=cmd+['-f',str(pg/'restore.yaml'),'--profile','restore']
            call(*rec,'up','-d','--wait','--no-deps','--no-build','--pull','never','restored')
            call(*rec,'up','-d','--no-deps','--no-build','--pull','never','proxy')
            call(sys.executable,'-u',pg/'verify.py','edge','recovered')
            call(sys.executable,'-u',out/'check-entries-pg.py','read')
            call(*rec,'exec','-T','-e','PYTHONPATH=/app','restored','python','-B','-u','-',
                 input=(out/'workspace-pg.py').read_bytes())
            for probe in ('limits','migration'):
                call(*rec,'cp',str(src/(probe+'.py')),'restored:/tmp/'+probe+'.py')
                call(*rec,'exec','-T','-e','PYTHONPATH=/app','restored','python','/tmp/'+probe+'.py')
            call(*rec,'stop','proxy','restored')
            call(*cmd,'up','-d','--wait','--no-build','--pull','never','api','proxy')
            call(sys.executable,'-u',pg/'verify.py','read')
        elif action=='verify':
            call(sys.executable,'-u',pg/'verify.py','edge','pair')
        elif action=='workspace':
            call(*cmd,'exec','-T','-e','PYTHONPATH=/app','api','python','-B','-u','-',
                 input=(out/'workspace-pg.py').read_bytes())
        elif action=='channels':
            call(sys.executable,'-u',out/'check-entries-pg.py','create')
        elif action=='traffic':
            call(sys.executable,'-u',pg/'verify.py','traffic')
        elif action=='media':
            call(*cmd,'exec','-T','api','ffmpeg','-v','error','-f','lavfi','-i','color=c=gray:s=128x96:r=8','-t','1','-c:v','mpeg4','/tmp/synthetic.mov')
            call(*cmd,'cp','api:/tmp/synthetic.mov',str(pg/'lab'/'synthetic.mov'))
            call(sys.executable,'-u',pg/'media.py')
        elif action in ['events','race']:
            call(sys.executable,'-u',pg/(action+'.py'))
        else:raise ValueError(action)
