const {chromium}=require('./lab/node_modules/playwright-core')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const data=require('./lab/http-session.json')
const views=require('./lab/views-'+data.prefix+'.json')
const panels=process.argv[3]==='panels'
const home=__dirname, B='http://127.0.0.1:15294',H='http://127.0.0.1:15293',api='http://127.0.0.1:18248'
const dest=path.join(home,'http-ui-'+data.prefix)
const network=path.join(home,process.argv[2]+'-requests.jsonl')
fs.mkdirSync(dest,{recursive:true})
const sc=(p,t)=>p.getByText(t,{exact:true}).filter({visible:true}).first()
const tap=async(p,t)=>sc(p,t).click()
const text=async p=>(await p.locator('body').innerText()).replace(/【指南上下文】.*/g,'').slice(-600)
const wait=async(p,n=350)=>p.waitForTimeout(n)
const opt={timeout:7500}
let scenario='open',pages=[],errors=[]
async function shot(p,name,widths,reference){
 if(panels)name='panels-'+name
 reference ||= ({initial:'product',edit:'source-edit',review:'approve',trials:'new-trial',sign:'authorize',signed:'published','new-product':'cup'})[name]
 for(const width of widths){
  const png=path.resolve(home,'../../docs/prototypes/ling/screens/'+(reference||name)+'-'+width+'.png')
  const height=fs.existsSync(png)?fs.readFileSync(png).readUInt32BE(20):width<600?809:900
  await p.setViewportSize({width,height})
  await wait(p)
  if(name==='review'){
    const size=await p.locator('.lradio input[type=radio]:checked').boundingBox()
    assert(size && size.width>=16 && size.width<=22 && size.height<=22)
  }
  const metrics=await p.evaluate(()=>({outer:document.documentElement.scrollWidth,inner:innerWidth,problems:[...document.querySelectorAll('.product-frame,.studio-page,.desk,.ling-flow,.ling-shell')].filter(e=>e.scrollWidth-e.clientWidth>2).map(e=>[e.className,e.scrollWidth,e.clientWidth])}))
  console.log(name,width,JSON.stringify(metrics))
  await p.screenshot({path:path.join(dest,name+'-'+width+'.png')})
  assert.equal(metrics.outer,metrics.inner)
  assert(!await p.locator('vite-error-overlay').count())
  assert(!metrics.problems.length)
 }
}
async function page(browser,width,role){
 let ctx=await browser.newContext({viewport:{width,height:900},isMobile:width<600,hasTouch:width<600,deviceScaleFactor:1,locale:'zh-CN'})
 await ctx.route('**/*',r=>/^(http:\/\/127\.0\.0\.1:(15293|15294|18248)\/|blob:|data:)/.test(r.request().url())?r.continue():r.abort())
 ctx.on('response',r=>{
   const path=new URL(r.url()).pathname
   if(!/^\/(api|g|media|internal\/api)\//.test(path))return
   fs.appendFileSync(network,JSON.stringify({role:path.startsWith('/internal/')?'ops':role||'buyer',path,status:r.status(),method:r.request().method(),time:Date.now()})+'\n')
 })
 const p=await ctx.newPage();pages.push(p)
 p.setDefaultTimeout(19000);p.setDefaultNavigationTimeout(45000)
 p.on('pageerror',e=>{errors.push(e.message);console.error('js',e.message)})
 p.on('response',async r=>{if(r.status()>=400)console.log('http',r.status(),new URL(r.url()).pathname,(await r.json().catch(()=>({}))).detail?.toString().slice(0,120))})
 if(role){
  const login=await p.request.post(B+'/api/merchant/login',{data:{username:data.prefix+role,password:data.password}})
  assert.equal(login.status(),200)
  const {access_token:token,user,merchant}=await login.json()
  await ctx.addInitScript(d=>{
    if(!localStorage.getItem('akkk_merchant_auth_v2')&&!sessionStorage.getItem('test-initialized'))
      localStorage.setItem('akkk_merchant_auth_v2',JSON.stringify(d))
    sessionStorage.setItem('test-initialized','yes')
  },{token,user,merchant})
  await p.goto(B+(role==='owner'?'/guides':'/'));await wait(p,1000)
  if(role==='owner')await sc(p,'发布新产品').waitFor({timeout:45000})
 }
 return p
}
async function openOps(p){
 await p.goto(api+'/internal/')
 await p.getByLabel('运营账号').fill('ops_case')
 await p.getByLabel('登录密码').fill(data.password)
 await p.getByRole('button',{name:'登录运营台'}).click()
 await p.getByRole('heading',{name:'交付队列'}).waitFor({timeout:25000})
}
async function firstRelease(browser){
 const p=await page(browser,900,'owner')
 scenario='start'
 await tap(p,'发布新产品')
 const name='F'+Date.now().toString().slice(-5)
 const create=(name,text)=>({name,mimeType:'text/plain',buffer:Buffer.from(text)})
 const primary=create('本款说明书.txt','第1页\n品牌：纸岸\n产品名称：便携画板\n型号：'+name+'\n第2页\n使用教程｜放入画纸｜沿导槽放入画纸。｜画纸平整。')
 const conflict=create('补充说明.txt','型号：'+name+'\n使用教程｜放入画纸｜沿导槽放入画纸。｜纸面略弯。')
 const widths=[600,900,1440]
 const withImage=process.argv[2]==='illustrated'
 const files=[primary,conflict]
 if(withImage){
   const png=await p.evaluate(()=>{const c=document.createElement('canvas');c.width=230;c.height=170;const x=c.getContext('2d')
      x.fillStyle='#f9fafb';x.fillRect(0,0,230,170);x.fillStyle='#bcc7d4';x.fillRect(17,16,196,134);x.fillStyle='#fff';x.fillRect(28,25,174,116)
      x.fillStyle='#374151';x.fillRect(86,9,58,26);return c.toDataURL().split(',')[1]})
   files.push({name:'合成画板示意.png',mimeType:'image/png',buffer:Buffer.from(png,'base64')})
 }
 await p.locator('.wizard input[type=file]').setInputFiles(files)
 await sc(p,'补充说明.txt').waitFor()
 if(withImage){
   await p.getByRole('checkbox',{name:/允许制作图片副本/}).click()
   await p.getByText(/有展示许可/).first().waitFor()
 }
 await shot(p,'upload',widths,'start')
 await p.getByRole('checkbox',{name:/仅允许本次/}).check()
 await tap(p,'生成产品初稿')
 await sc(p,'暂缓这一项').waitFor()
 await shot(p,'conflict',widths)
 await p.locator('button').filter({hasText:/本款说明书.*画纸平整/}).first().click()
 scenario='purpose'
 const f=p.locator('fieldset').filter({hasText:'允许买家查看'})
 assert.equal(await f.count(),1)
 if(withImage)await p.getByLabel('整机图').selectOption({index:1})
 for(const c of await f.getByRole('checkbox').all())await c.check()
 await shot(p,'initial',widths)
 const save=p.waitForResponse('**/guide-intake/adopt',opt)
 await tap(p,'保存为产品私稿')
 const d=await (await save).json()
 assert.equal(d.targets.length,1)
 assert.equal(d.targets[0].steps[0].expected_result,'画纸平整。')
 scenario='edit'
 await p.locator('.check-item button.lcell').first().click()
 await tap(p,'修改用途并重核')
 await p.locator('form.lbox select').first().selectOption({index:1})
 await shot(p,'edit',widths)
 const edit=p.waitForResponse('**/guide-edit',opt)
 await tap(p,'存回初稿')
 const edited=await (await edit).json()
 assert(edited.targets[0].rev>d.targets[0].rev)
 scenario='review'
 const row=p.locator('.check-item').first()
 await row.locator('button.lcell').click()
 await row.getByRole('radio').first().check()
 if(withImage)await row.locator('.review-pictures img').waitFor()
 await row.getByRole('checkbox').check()
 await shot(p,'review',widths)
 const freeze=p.waitForResponse(r=>r.url().endsWith('/candidates')&&r.request().method()==='POST',opt)
 await tap(p,'登记核准，进入试用')
 assert.equal((await freeze).status(),200)
 scenario='trial'
 await sc(p,'核对发布范围').waitFor()
 await shot(p,'trials',widths)
 let count=0
 while(await sc(p,'核对发布范围').isDisabled()){
   assert(++count<=14)
   const target=p.locator('button.lcell').filter({hasNotText:'已通过'}).first()
   console.log('走查',await target.innerText())
   await target.click()
   await sc(p,'重新试走').waitFor()
   await wait(p,550)
   const body=await text(p)
   if(body.includes('私稿试问')){
      const question=p.getByLabel('试问内容')
      if(body.includes('缺少依据')) await question.fill('能机洗吗')
      else if(!await question.inputValue())await question.fill('放入画纸')
      await tap(p,'试问小灵')
   }else{
      if(body.includes('检查能否顺利交给店铺'))await tap(p,'做不到，请店铺协助')
      else{
       await tap(p,'已查看，核对结果')
       const matched=p.locator('.results button').filter({hasText:/符合预期/})
       await matched.waitFor()
       assert((await matched.innerText()).includes('画纸平整'))
       await matched.click()
      }
   }
   await tap(p,'确认此项通过')
   await sc(p,'核对发布范围').waitFor()
 }
 scenario='sign'
 await tap(p,'核对发布范围')
 await p.getByLabel('签发负责人').fill(data.prefix+'owner')
 await p.getByLabel('授权依据').fill('本地测试负责人直接核准')
 await p.getByRole('checkbox',{name:/身份授权/}).check()
 await shot(p,'sign',widths)
 await tap(p,'发布 '+name+' 第 1 版')
 await sc(p,'打开买家入口').waitFor()
 await shot(p,'signed',widths)
 const url=await sc(p,'打开买家入口').getAttribute('href')
 assert(url.startsWith(H+'/g/'))
 const buy=await page(browser,390)
 await buy.goto(url);await wait(buy,1200)
 assert((await text(buy)).includes(name))
 await shot(buy,'new-product',[320,390,430])
 console.log('PASS',name,count)
}
async function explore(browser){
 for(const code of ['Q7','L2','M4','T8']){
  const p=await page(browser,390)
  const redirect=await p.request.get(H+'/g/'+views[code].entry,{maxRedirects:0})
  console.log(code,'redirect',redirect.status())
  await p.goto(H+'/g/'+views[code].entry);await wait(p,1300)
  console.log(code,await text(p))
  await shot(p,code+'-home',[320,390,430])
 }
 const p=await page(browser,900,'cs')
 console.log('service',await text(p))
}
;(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking']})
 try{
 const mode=process.argv[2]
 if(['merchant','illustrated'].includes(mode)&&!process.argv[3])await firstRelease(browser)
 else if(mode==='explore')await explore(browser)
 else await require('./'+mode+'.cjs')({browser,views,page,tap,sc,shot,wait,text,api,H,B,openOps,model:panels?'DX9':'NX9'})
 assert(!errors.length)
 }catch(err){
   console.log(scenario,await text(pages.at(-1)).catch(()=>''))
   await pages.at(-1)?.screenshot({path:path.join(dest,process.argv.slice(2).join('-')+'-'+scenario+'-error.png')})
   throw err
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
