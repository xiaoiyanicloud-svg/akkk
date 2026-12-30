/* 只连接本轮回环环境。用页面表单逐步开通和操作，不在数据库写业务记录。 */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const lab=path.join(__dirname,'lab'),screens=path.join(__dirname,'screens')
const d=require('./lab/local.json'), {api:A,admin:B,h5:H}=d
const mode=process.argv[2], who=process.argv[3]||'owner'
assert(/^[a-z0-9_-]+$/.test(mode)&&/^[a-z0-9_-]+$/.test(who))
assert([A,B,H].every(t=>/^http:\/\/127\.0\.0\.1:(18629|15629|15630)$/.test(t)))
fs.mkdirSync(screens,{recursive:true})
const file=f=>path.join(lab,'files',f)
const state=k=>path.join(lab,k+'.state.json')
const log=(k,v)=>fs.appendFileSync(path.join(__dirname,k+'.jsonl'),JSON.stringify({mode,who,...v})+'\n')
const store=(k,v)=>fs.writeFileSync(path.join(lab,k+'.json'),JSON.stringify(v))
const load=k=>JSON.parse(fs.readFileSync(path.join(lab,k+'.json')))
const say=(k,v)=>{console.log(k,JSON.stringify(v));log('observations',{step:k,data:v})}
const txt=p=>p.locator('body').innerText()
const wait=(p,t=250)=>p.waitForTimeout(t)
const el=(p,t)=>p.getByText(t,{exact:true}).filter({visible:true}).first()
const click=(p,t)=>el(p,t).click()
const seen=(p,t)=>el(p,t).waitFor()
const net=(p,t,method='POST')=>p.waitForResponse(r=>new URL(r.url()).pathname.endsWith(t)&&r.request().method()===method)
const save=(p,k=who)=>p.context().storageState({path:state(k)})
let pages=[],browser
async function page(role,width=900,use=true){
 const ctx=await browser.newContext({locale:'zh-CN',viewport:{width,height:width<600?820:900},deviceScaleFactor:1,
   isMobile:width<600,hasTouch:width<600,storageState:use&&fs.existsSync(state(role))?state(role):undefined})
 await ctx.route('**/*',r=>[A,B,H].includes(new URL(r.request().url()).origin)||/^(blob:|data:)/.test(r.request().url())?r.continue():r.abort())
 ctx.on('response',r=>{
   const u=new URL(r.url())
   if(!/^\/(api|g|internal|uploads|cdn)\//.test(u.pathname))return
   log('requests',{role,path:u.pathname.replace(/(receipts?\/)[^/]+/g,'$1*'),method:r.request().method(),status:r.status(),at:Date.now()})
   if(r.status()>=400)console.log('HTTP',r.status(),u.pathname.slice(0,104))
 })
 const p=await ctx.newPage();pages.push(p)
 p.setDefaultTimeout(8000);p.setDefaultNavigationTimeout(28000)
 p.on('pageerror',e=>say('pageerror',e.message.slice(0,185)))
 p.on('dialog',dialog=>{console.log('dialog',dialog.message().slice(0,100));dialog.accept()})
 return p
}
const desk=[600,768,899,900,1440],mobile=[320,390,430]
async function shot(p,id,widths=[900]){
 const prev=p.viewportSize()
 for(const width of widths){
  await p.setViewportSize({width,height:width<600?820:900});await wait(p,180)
  const box=await p.evaluate(()=>({outer:document.documentElement.scrollWidth,inner:innerWidth,
    clipped:[...document.querySelectorAll('.product-frame,.studio-page,.desk,.ling-flow,.ling-shell,.lpanel,.lbox,main,form,.lcell,.ak-panel,.wzone')].filter(e=>e.clientWidth>0&&e.scrollWidth>e.clientWidth+3).map(e=>[e.className,e.scrollWidth,e.clientWidth]).slice(0,6)}))
  log('viewports',{id,width,...box})
  if(box.outer>width||box.clipped.length)console.log('layout',id,width,JSON.stringify(box))
  await p.screenshot({path:path.join(screens,id+'-'+width+'.png'),animations:'disabled'})
 }
 await p.setViewportSize(prev)
}
async function login(p,role=who,pass=d.seller,route='/'){
 await p.goto(B+route)
 await p.getByPlaceholder('请输入账号').fill(d.prefix+role)
 await p.getByPlaceholder('请输入密码').fill(pass)
 const pending=net(p,'/merchant/login');await click(p,'登录工作台')
 assert.equal((await pending).status(),200)
 await p.waitForURL(url=>url.pathname!='/login');await wait(p,1100);await save(p,role)
}
async function ops(p){
 await p.goto(A+'/internal/')
 await p.getByLabel('运营账号').fill('ops_review')
 await p.getByLabel('登录密码').fill(d.pwd)
 await click(p,'登录运营台')
 await p.getByRole('heading',{name:'交付队列'}).waitFor()
}
async function onboard(p,role=who,channel='STANDARD_DIRECT'){
 await click(p,'开通企业')
 const form=p.locator('form')
 for (const [name,value] of Object.entries({name:'合成澄泉演练店',reference:d.prefix+'-'+role,username:d.prefix+role,password:d.seller})){
  await form.locator('input[name='+name+']').fill(value)
 }
 await form.locator('select[name=channel]').selectOption(channel)
 for(const s of await form.getByRole('checkbox').all())await s.check()
 await click(p,'核对开通信息')
 const req=net(p,'/onboarding');await click(p,'确认并开通')
 const result=await req;assert.equal(result.status(),200)
 await seen(p,'开通回执');await shot(p,'00-'+role+'-ops',[600])
 await click(p,'返回交付队列');await wait(p)
}
async function guides(p){
 await p.goto(B+'/guides');await seen(p,'发布新产品');await wait(p,400)
}
async function put(p,files){
 const binary=files.some(s=>typeof s!=='string')
 const chosen=files.map(s=>typeof s!=='string'?s:!binary?file(s):{name:s,mimeType:s.endsWith('.pdf')?'application/pdf':'text/plain',buffer:fs.readFileSync(file(s))})
 await p.locator('.wizard input[type=file]').first().setInputFiles(chosen)
 await wait(p,120)
 await p.getByRole('button',{name:'选择文件'}).waitFor({timeout:25000});await wait(p,100)
}
async function inspect(p,allow=true){
 if(allow)await p.getByRole('checkbox',{name:/仅允许本次/}).check()
 const req=net(p,'/guide-intake/inspect')
 await click(p,allow?'生成产品初稿':'关闭整理，手动建稿')
 const r=await req;const a=await r.json()
 say('inspect',{status:r.status(),mode:a.source,models:a.models?.map(x=>x.code),files:a.files?.map(x=>[x.name,x.status,x.lines.length,x.reason]),targets:a.targets?.map(x=>x.title),conflicts:a.conflicts?.length,notices:a.notices,detail:typeof a.detail==='string'?a.detail:''})
 await wait(p,300);return a
}
async function bootstrap(){
 const o=await page('ops',900,false);await ops(o)
 for(const role of ['owner','intake','amazon','manual','natural','revise','labcase'])await onboard(o,role,role==='amazon'?'AMAZON_PURE_SUPPORT':'STANDARD_DIRECT')
 const p=await page('owner',900,false);await p.goto(B+'/');await seen(p,'登录工作台')
 await shot(p,'01-login',[600])
 await login(p,'owner');say('landing',[new URL(p.url()).pathname,(await txt(p)).slice(0,320)])
 await shot(p,'02-landing',desk)
 await p.locator('a[href="/guides"]').first().click();await seen(p,'发布新产品')
 await shot(p,'03-empty',desk);say('empty',(await txt(p)).slice(-600))
 await click(p,'发布新产品');await seen(p,'选择文件');await shot(p,'04-start',desk)
 await put(p,['原生说明书.pdf','整机.png','适配表.xlsx','损坏.png','说明书副本.pdf','可编辑说明书.docx'])
 await shot(p,'05-mixed',desk);say('mixed',(await txt(p)).slice(-1000));await save(p)
 await inspect(p);await shot(p,'06-inspect',desk);say('initial',(await txt(p)).slice(-1050));await save(p)
}
;(async()=>{
 browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking']})
 try{
   if(mode==='bootstrap')await bootstrap()
   else await require('./'+mode+'.cjs')({A,B,H,lab,d,who,file,store,load,log,say,txt,wait,el,click,seen,net,save,page,shot,desk,mobile,login,ops,onboard,guides,put,inspect,assert})
   console.log('DONE',mode)
 }catch(e){
   const p=pages.at(-1)
   if(p){console.log('停在',(await txt(p).catch(()=>'')).slice(-950));await p.screenshot({path:path.join(lab,mode+'-error.png')}).catch(()=>{})}
   console.error(String(e).slice(0,440),e.stack?.split('\n').filter(s=>s.includes('.cjs:')).slice(0,3));process.exitCode=1
 }finally{await browser.close()}
})()
