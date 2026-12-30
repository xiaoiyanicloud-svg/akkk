// 只在从合成主库复制出来的短期副本运行。禁用对外请求，不保存会话。
const {chromium}=require('playwright-core'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const d=require('./lab/local.json'),A='http://127.0.0.1:18639',B='http://127.0.0.1:15639',H='http://127.0.0.1:15640'
;(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking']})
 const wait=(p,ms=350)=>p.waitForTimeout(ms)
 const txt=p=>p.locator('body').innerText()
 const el=(p,t)=>p.getByText(t,{exact:true}).filter({visible:true}).first(),click=(p,t)=>el(p,t).click()
 const net=(p,tail,method='POST')=>p.waitForResponse(r=>new URL(r.url()).pathname.endsWith(tail)&&r.request().method()===method)
 const mode=process.argv.slice(2)
 const seen=(p,t)=>el(p,t).waitFor()
 const errors=[],requests=[]
 let last=null,current=''
 const page=async(role,w=900)=>{
  const p=await browser.newPage({viewport:{width:w,height:w>=600?900:820},isMobile:w<600,hasTouch:w<600,locale:'zh-CN'})
  last=p;p.setDefaultTimeout(7000);p.setDefaultNavigationTimeout(24000)
  await p.route('**/*',r=>[A,B,H].includes(new URL(r.request().url()).origin)||/^(blob:|data:)/.test(r.request().url())?r.continue():r.abort())
  p.on('response',r=>{
   const u=new URL(r.url())
   if(!/^\/(api|g|uploads|cdn)\//.test(u.pathname))return
   requests.push({role,mode:'compat-'+current,path:u.pathname.replace(/(receipts?\/)[^/]+/g,'$1*'),method:r.request().method(),status:r.status()})
   if(r.status()>=400)console.log('HTTP',r.status(),u.pathname.replace(/(receipts?\/)[^/]+/g,'$1*'))
  })
  p.on('pageerror',e=>errors.push(e.name))
  p.on('dialog',dialog=>dialog.accept())
  return p
 }
 const login=async(role,pass=d.seller,w=1440)=>{
  const p=await page(role,w)
  await p.goto(B+'/login')
  await p.getByPlaceholder('请输入账号').fill(d.prefix+role)
  await p.getByPlaceholder('请输入密码').fill(pass)
  const req=net(p,'/merchant/login');await click(p,'登录工作台')
  assert.equal((await req).status(),200)
  await p.waitForURL(u=>!u.pathname.endsWith('/login'));await wait(p,560)
  return p
 }
 const picture=async(p,id,ws)=>{
  const prev=p.viewportSize()
  for(const w of ws){
   await p.setViewportSize({width:w,height:w>=600?900:820});await wait(p,240)
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),w)
   const file='compat-'+id+'-'+w+'.png'
   await p.screenshot({path:path.join(__dirname,'lab',file),animations:'disabled'})
  }
  await p.setViewportSize(prev)
 }
 try{
  for(current of mode){
   console.log('TEST',current)
   await require('./compat-'+current+'.cjs')({A,B,H,d,assert,page,txt,el,click,net,login,wait,seen,picture})
   console.log('PASS',current)
  }
  assert.equal(errors.length,0)
  assert(!requests.some(r=>r.status>=500))
  const stem=mode[0].startsWith('more')?'ui-'+mode.join('-'):'compat-routes'
  fs.writeFileSync(path.join(__dirname,stem+'.jsonl'),requests.map(r=>JSON.stringify(r)).join('\n')+'\n')
  console.log('PASS',requests.length,'browser requests, no page errors or 5xx')
 }catch(e){
  if(last&&current!=='team')await last.screenshot({path:path.join(__dirname,'lab','compat-'+current+'-problem.png')}).catch(()=>{})
  console.error(e.name,e.message.split('\n')[0].slice(0,125),e.stack.split('\n').filter(x=>x.includes('.cjs:')).slice(-3))
  process.exitCode=1
 }finally{await browser.close()}
})()
