from pathlib import Path
import html,json,re,struct,collections
base=Path(__file__).resolve().parent
groups=[(0,'建店与交资料'),(13,'首次签发'),(20,'上传与冲突'),(30,'手动与站内'),(40,'买家与客服'),(52,'改稿与换版'),(61,'部署与回读'),(69,'暂停与重签'),(77,'边界复测')]
labels='''00 运营开通合成店
01 工作台登录
02 登录落点
03 空工作台
04 新品起步
05 混传六件
06 第一份初稿
07 换标签后
08 部件代号阻断
09 更换原件
10 默认门禁
11 仅登记核准
12 总览状态
20 单件失败重试
21 普通说明书
22 可读范围
23 201 页混传
24 第 17 件
25 选择型号
26 冲突与暂缓
27 步骤内加图
28 加图后存稿
30 人工定位
31 手填型号被拒
34 亚马逊站内
40 说明与依据
41 开箱清点
42 离线重验与完成
43 失败交接
44 无政策补件
45 服务页
46 正式问答
47 团队与客服
48 客服接待
49 待跟进
50 多单队列
51 查码
52 已发产品总览
53 未核准服务说明
54 分栏与版本
55 补传同名目标
56 旧目标可编辑范围
61 样贴与导出
62 退回复核
63 浏览器模拟验样
64 群告警与合规
65 离线包说明
66 看板与对账
67 同题复问
68 包内 HTML
69 版本记录
70 暂停前后
71 历史版复制
72 恢复草稿
73 重新指定用途
75 旧页面重验
77 收件压力与选型
78 关闭写入后回读'''
labels=dict(x.split(' ',1) for x in labels.splitlines())
suffix={'buyer':'原码回读','receipt':'签发回执','walk1':'第一条试走','walk2':'第二条试走','review':'逐项核准','checklist':'开箱清单','sign':'签发前确认','probe':'公开试问','pending':'签发回执待查','trials':'必测清单','q':'试走结果','reuse':'沿用核准稿'}
series={'13':'直销首发','32':'手动首发','33':'站内首发','57':'直销第二版','74':'手动恢复','76':'直销第三版'}
specific={'70-existing':'旧页展开原文','70-locked':'新开入口阻断','75-category':'旧目录仍见操作','75-open':'点进任务被拦','75-next':'操作中被拦','75-service':'已加载的服务信息','78-offline-local':'解压打开后仍为空','78-default':'关写后正式版可读','53-write':'服务备注写入','53-contact':'服务页直接公开','53-answer':'助手复述备注','67-fresh-0':'买家首次问湿巾','67-publictest-0':'商家公开问湿巾','77-only':'只留指定一款','77-six':'六款分离','77-large':'大文档与坏图'}
focus={'05-mixed','08-code-rejected','10-gate','12-desk','13-trials','13-receipt','21-normal','22-read','23-pages','24-17-files','28-inline-save','31-manual-block','34-amazon-service','42-offline','43-handoff','53-answer','53-write','53-contact','55-same-title','56-editor','57-receipt','67-fresh-0','67-publictest-0','70-locked','74-pending','75-category','75-open','75-next','78-offline-local'}
cards=[]
vps={(v['id'],v['width']):v for v in map(json.loads,(base/'viewports.jsonl').read_text(encoding='utf8').splitlines())}
for f in sorted((base/'screens').glob('*.png')):
    name,w=f.stem.rsplit('-',1);num=name.split('-')[0]
    ver=int(num) if num.isdigit() else 41
    kind=next(k for i,k in reversed(groups) if i<=ver)
    width,h=struct.unpack('>II',f.read_bytes()[16:24])
    item=vps[(name,width)]
    assert int(w)==width and item['outer']<=width and not item['clipped'],name
    title=specific.get(name) or (series[num]+' · '+suffix.get(name.split('-')[-1],'试用') if num in series else labels.get(num,'清单补测'))
    cards.append(dict(t=title,id=name,w=width,h=h,g=kind,focus=name in focus))
p='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>从空店到第三版 · 整改前现场</title>
<style>*{box-sizing:border-box}body{margin:0;background:#f5f6f8;color:#111827;font:15px/1.6 "Microsoft YaHei",system-ui,sans-serif}header,main,nav{max-width:1550px;margin:auto;padding:24px 4vw}h1{line-height:1.25;font-size:clamp(23px,3vw,38px);margin:8px 0}p{max-width:850px;color:#495366;margin:6px 0}a{color:#2563eb;text-decoration:none}nav{display:flex;gap:9px;align-items:center;flex-wrap:wrap;position:sticky;top:0;background:#f5f6f8;z-index:1;padding-block:12px;border-bottom:1px solid #eaecf0}select,button,input{max-width:100%;border:1px solid #c6ceda;border-radius:6px;background:white;padding:9px;font:inherit}button{cursor:pointer}button[aria-pressed=true]{background:#111827;color:white}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(295px,100%),1fr));gap:15px}article{border:1px solid #eaecf0;background:#fff;border-radius:10px;overflow:hidden}article button{width:100%;height:300px;background:#e9edf3;display:block;border:none;border-radius:0;padding:5px}article img{width:100%;height:100%;object-fit:contain;object-position:top}article div{padding:12px 15px}small{color:#546179}dialog{border:0;padding:0;border-radius:8px;max-width:98vw;max-height:98vh}dialog section{display:flex;align-items:center;gap:10px;justify-content:center;padding:7px}dialog img{display:block;max-width:96vw;max-height:85vh;object-fit:contain;margin:auto}dialog::backdrop{background:#111827bd}:focus-visible{outline:3px solid #2563eb}</style>
<header><small>一物一灵　/　2026.12.29　/　基线 22f7ee4</small><h1>从空店到第三版</h1><p>本机合成演练，以下为整改前截图。选择阶段和宽度后，点图查看，可用左右方向键切换。复制的服务承诺仅为测试用语，验样只在浏览器模拟。</p><a href="README.md">报告</a>　<a href="functional-matrix.md">功能矩阵</a>　<a href="coverage.md">接口索引</a></header>
<nav><button id="focusBtn" aria-pressed="true">只看重点</button><select id="stage" aria-label="流程阶段"><option value="">全部阶段</option></select><select id="width" aria-label="屏幕宽度"><option value="">全部宽度</option></select><input type="search" id="query" placeholder="查找标题或编号" aria-label="查找标题或编号"><span id="count" aria-live="polite"></span></nav><main></main>
<dialog><section><button id="prev">上一张</button><a id="direct" target="_blank" rel="noopener">原图</a><button id="next">下一张</button><button id="close">关闭</button></section><img id="large" alt=""></dialog>
<script>const rows=CARDS
const el=x=>document.querySelector(x), dialog=el('dialog'), group=el('#stage'), width=el('#width'), focusBtn=el('#focusBtn')
for(const v of new Set(rows.map(o=>o.g)))group.add(new Option(v,v))
for(const v of [320,390,430,600,900,1440])width.add(new Option(v+' px',v))
let visible=[],num=0
const src=r=>'screens/'+r.id+'-'+r.w+'.png'
function show(i){num=(visible.length+i)%visible.length;const r=visible[num];el('#large').src=el('#direct').href=src(r);el('#large').alt=r.t;el('#direct').textContent=r.t+' · '+r.w+' px 原图';if(!dialog.open)dialog.showModal()}
function render(){const q=el('#query').value.trim().toLowerCase();visible=rows.filter(r=>(focusBtn.ariaPressed!=='true'||r.focus)&&(!group.value||group.value===r.g)&&(!width.value||+width.value===r.w)&&(r.t+r.id).toLowerCase().includes(q));el('#count').textContent=visible.length+' / '+rows.length+' 张'
el('main').innerHTML=visible.map((r,i)=>'<article><button onclick="show('+i+')"><img loading="lazy" src="'+src(r)+'" alt="'+r.t+'"></button><div><b>'+r.t+'</b><br><small>'+r.id+'　'+r.w+' × '+r.h+'</small></div></article>').join('')||'<p>没有匹配截图。可关闭「只看重点」或清除筛选。</p>'}
focusBtn.onclick=()=>{focusBtn.ariaPressed=String(focusBtn.ariaPressed!=='true');render()};group.onchange=width.onchange=el('#query').oninput=()=>{focusBtn.ariaPressed='false';render()}
el('#prev').onclick=()=>show(num-1);el('#next').onclick=()=>show(num+1);el('#close').onclick=()=>dialog.close()
document.onkeydown=e=>{if(dialog.open&&e.key==='ArrowRight')show(num+1);if(dialog.open&&e.key==='ArrowLeft')show(num-1)}
render()</script></html>'''
(base/'gallery.html').write_text(p.replace('CARDS',json.dumps(cards,ensure_ascii=False)),encoding='utf8')
print('PASS',len(cards),len({c['id'] for c in cards}),collections.Counter(c['w'] for c in cards))
