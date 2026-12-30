const {chromium}=require('./lab/node_modules/playwright-core')
const assert=require('node:assert/strict')
const fs=require('node:fs')
const admin='http://127.0.0.1:15296', front='http://127.0.0.1:15295'
const model='studymerchant',path='/api/v1/merchant/products/'+model,mode=process.argv[2]
const origin='http://127.0.0.1:18249'
const pageErrors=[], screens=[]
const control=(p,name)=>p.getByText(name,{exact:true}).filter({visible:true}).first()
const tap=(p,name)=>control(p,name).click()
const wait=(p,name)=>control(p,name).waitFor()
const shot=async(p,scene,widths=[900])=>{
 for(const width of widths) {
   const png=__dirname+'/../../docs/prototypes/ling/screens/'+scene+'-'+width+'.png'
   const height=fs.existsSync(png)?fs.readFileSync(png).readUInt32BE(20):924
   await p.setViewportSize({width,height})
   await p.waitForTimeout(260)
   const metrics=await p.evaluate(()=>{
    const f=document.querySelector('.product-frame'), m=document.querySelector('.studio-page')
    if (f) f.scrollTo(0,0)
    return {width:innerWidth,scrollWidth:document.documentElement.scrollWidth,frame:f&&[f.clientWidth,f.scrollWidth],body:m&&[m.offsetLeft,m.offsetTop,m.clientWidth,m.scrollWidth,m.scrollHeight]}
   })
   console.log(scene,JSON.stringify(metrics))
   assert.equal(metrics.width,metrics.scrollWidth)
   if(metrics.frame) assert.equal(metrics.frame[0],metrics.frame[1])
   if(metrics.body) assert.equal(metrics.body[2],metrics.body[3])
   await p.screenshot({path:__dirname+'/actual/'+scene+'-'+width+'.png',animations:'disabled'})
  if(scene==='receipt' && width===600) {
    await p.setViewportSize({width,height:1024})
    await p.screenshot({path:'receipt-full-600.png',animations:'disabled'})
  }
 }
 await p.setViewportSize({width:900,height:984})
}
const run=async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',args:['--disable-background-networking']})
 async function page(role){
   const ctx=await browser.newContext({viewport:{width:role?900:390,height:role?984:845},deviceScaleFactor:1,locale:'zh-CN',colorScheme:'light'})
   await ctx.route('**/*',r=>/^(http:\/\/127\.0\.0\.1:(18249|15295|15296)\/|blob:|data:)/.test(r.request().url())?r.continue():r.abort())
   const p=await ctx.newPage(); screens.push(p)
   p.setDefaultTimeout(20000)
   p.setDefaultNavigationTimeout(35000)
   p.on('pageerror',e=>{pageErrors.push(e.message);console.log('ERR',e.message)})
   p.on('response',async r=>{if(r.status()>=400) console.log('response',r.status(),r.url(),(await r.text().catch(()=>'' )).slice(0,190))})
   if(role){
    const login=await ctx.request.post(admin+'/api/merchant/login',{data:{username:'purespring_'+role,password:require('./lab/scripts/seeds/purespring.json').users[0].password}})
    assert.equal(login.status(),200)
    const {access_token:token,user,merchant}=await login.json()
    p.headers={Authorization:'Bearer '+token}
    await ctx.addInitScript(data=>localStorage.setItem('akkk_merchant_auth_v2',JSON.stringify(data)),{token,user,merchant})
   }
   return p
 }
 const desk=async()=>{
   const p=await page('boss')
   await p.goto(admin+'/guides')
   await p.locator('.model-picker select').selectOption(model)
   await p.locator('.studio .welcome h1').filter({hasText:'Q7'}).waitFor()
   await p.locator('.device img').first().waitFor()
   return p
 }
 const read=async(p)=> (await p.request.get(admin+path+'/lookups',{headers:p.headers})).json()
 const saveBtn=(p)=>control(p,'保存横条款私稿')
 const openDraft=async(p)=>{
   await tap(p,'核对原表')
   await p.getByLabel('面板实拍图',{exact:true}).selectOption({label:'横条.png'})
   await p.locator('.work .drawing img').first().waitFor()
 }
 const select=async(p,n)=>p.locator('button.register').nth(n).click()
 const confirm=async(p,duty)=>{
   const panel=p.locator('.citation')
   await panel.getByRole('checkbox').first().check()
   if (duty==='service') await panel.getByRole('checkbox').nth(1).check()
   await tap(p,duty==='service'?'登记售后确认':'登记横条款技术确认')
   await wait(p,'已登记')
 }
 try {
  const p=await desk()
  const state=await read(p)
  console.log('基线',state.online.map(r=>[r.variant,r.rev,r.marking,!!r.service]),state.drafts.map(r=>[r.variant,r.rev,!!r.tech,!!r.service]))
  const sizes=[600,900,1440]
  if(mode==='history'){
    await tap(p,'版本记录')
    await p.waitForTimeout(900)
    console.log(await p.locator('.studio').innerText())
    await shot(p,'history-live')
    return
  }
  if(mode==='recheck'){
    await tap(p,'确认范围')
    await wait(p,'查看图片许可')
    assert(!await control(p,'冻结内容并试走').isVisible())
    assert(!await control(p,'继续上次冻结的试走').isVisible())
    await shot(p,'no-permission')
    return
  }
  if(mode==='revoke'){
    await tap(p,'日常操作与保养')
    await tap(p,'查看原表')
    await tap(p,'看实物')
    await p.getByLabel('整机图',{exact:true}).selectOption('')
    await saveBtn(p).click()
    await wait(p,'核对厂家回执')
    await confirm(p,'fit')
    await tap(p,'只发适配查询')
    await tap(p,'冻结内容并试走')
    await tap(p,'横条 · 查型号')
    await wait(p,'横条')
    const q=await page('boss')
    const proofs=new Map()
    for(const v of ['横条','圆环']){
      const published=await q.request.get(front+'/api/h5/models/'+model+'/published?entry='+model+'&lang=zh&target=lookup&variant='+encodeURIComponent(v))
      assert.equal(published.status(),200)
      const bundle=await published.json()
      assert(bundle.support_proof && bundle.variant===v)
      const query=new URLSearchParams(Object.fromEntries(['entry_code','lang','pack','spec','event_id','variant'].map(k=>[k,bundle[k]])))
      const url=admin+'/api/merchant/support/products/'+model+'?'+query
      const readScope=()=>q.request.get(url,{headers:{...q.headers,'X-Guide-Proof':bundle.support_proof}})
      assert.equal((await readScope()).status(),200)
      proofs.set(v,readScope)
    }
    const photo=state.online.find(r=>r.variant==='横条').photo_id
    const files=(await (await q.request.get(admin+'/api/v1/merchant/sources?product_id='+model,{headers:q.headers})).json()).items
    const file=files.find(f=>f.bindings.some(b=>b.binding_id===photo))
    const grant=file.bindings.find(b=>b.binding_id===photo)
    const res=await q.request.post(admin+'/api/v1/merchant/sources/'+file.source_id+'/bindings',{headers:q.headers,data:{
      request_key:'evidence-revoke-panel',product_id:model,version_no:file.version_no,binding_id:photo,
      expected_grant_rev:grant.grant_rev,decision:'grant',rights:['internal_read']
    }})
    assert.equal(res.status(),200)
    console.log('另一登录会话收窄横条图片',res.status())
    await tap(p,'横条')
    await wait(p,'重新试走')
    assert(!(await control(p,'确认此项通过').isVisible()))
    await shot(p,'revoked-trial')
    const after=await read(q)
    console.log('撤权后商家读到的正式款式',after.online.map(r=>r.variant))
    assert.deepEqual(after.online.map(r=>r.variant),['圆环'])
    for(const v of ['横条','圆环']){
      const reply=await proofs.get(v)()
      const old=await q.request.get(admin+'/api/merchant/support/products/'+model+'?variant='+v,{headers:q.headers})
      assert.equal(old.status(),409)
      assert(!(await reply.text()).includes('Q7-B'))
      const client=await q.request.get(front+'/api/h5/models/'+model+'/published?target=lookup&variant='+v)
      console.log('撤权后',v,'客服',reply.status(),'买家',client.status())
      assert.equal(reply.status(),v==='横条'?409:200)
      assert(!(await client.text()).includes('Q7-B'))
      if(v==='圆环')assert((await client.text()).includes('Q7-A'))
    }
    const b=await desk()
    await tap(b,'确认范围')
    await wait(b,'查看图片许可')
    assert(!await control(b,'冻结内容并试走').isVisible())
    await shot(b,'no-permission')
    return
  }
  if(mode==='initial'||mode==='all'){
    await shot(p,'overview')
    await p.setViewportSize({width:600,height:822})
    for(const item of ['manual','installation','troubleshooting','operation']) {
      await p.locator('.compact select').selectOption(item)
      await shot(p,item,[600])
      await p.setViewportSize({width:600,height:822})
    }
    await shot(p,'merchant',sizes)
    await tap(p,'线上第 1 版')
    assert(!(await p.locator('.studio').innerText()).includes('Q7-B'))
    await tap(p,'本次改款')
    await openDraft(p)
    await select(p,0)
    assert(await saveBtn(p).isDisabled())
    await shot(p,'proof')
    await tap(p,'稍后再核')
    await tap(p,'继续核对')
    assert(await saveBtn(p).isDisabled())
    assert.equal(await p.locator('button.register').first().getAttribute('aria-pressed'),'true')
    await select(p,1)
    assert(await saveBtn(p).isEnabled())
    await shot(p,'draft',sizes)
    if(mode==='initial')return
    const p2=await desk()
    await openDraft(p2)
    await select(p2,1)
    await saveBtn(p).click()
    await wait(p,'核对厂家回执')
    await saveBtn(p2).click()
    await wait(p2,'工作稿已更新，保留了你刚才的选择。')
    assert.equal(await p2.locator('button.register').last().getAttribute('aria-pressed'),'true')
    await shot(p2,'conflict')
    await tap(p2,'使用最新稿')
    await p2.close()
  } else if(mode==='fit'||mode==='service') {
    await tap(p,'日常操作与保养')
    const row=state.drafts.find(r=>r.variant==='横条')
    if(!row) {await openDraft(p);await select(p,1);await saveBtn(p).click()}
    else if(!row.tech) await tap(p,'登记厂家答复')
    else if(mode==='service'&&!row.service) await tap(p,'补齐售后依据')
    else await tap(p,'确认范围')
  }
  if(await control(p,'核对厂家回执').isVisible()||mode==='all') {
    if(mode!=='service'){
      await shot(p,'receipt',sizes)
      const selector=p.getByLabel('技术原文行')
      await selector.selectOption({index:0})
      await wait(p,'回执的面板、完整标记或结论不符，不能用于本次核准。')
      assert(!(await control(p,'登记横条款技术确认').isVisible()))
      await shot(p,'wrong-receipt')
      await selector.selectOption({index:1})
      await confirm(p,'fit')
      const readback=await (await p.request.get(origin+'/api/h5/models/'+model+'/published?target=lookup&variant=横条')).json()
      assert(!readback.lookup.answer)
      await tap(p,'只发适配查询')
    } else {
      await confirm(p,'service')
      await tap(p,'确认本次发布范围')
    }
  }
  await wait(p,'确认本次发布范围')
  console.log('到达范围页')
  if(mode!=='service')await shot(p,'scope')
  else await shot(p,'scope-service')
  await issue(p,mode==='service',sizes,read,page)
  if(mode==='all'){
    await tap(p,'补齐售后依据')
    await confirm(p,'service')
    await tap(p,'确认本次发布范围')
    await shot(p,'scope-service')
    await issue(p,true,sizes,read,page)
  }
  assert.deepEqual(pageErrors,[])
 } catch(e) {
  for(const p of screens) if(!p.isClosed()) {
    console.log(p.url(),(await p.locator('body').innerText()).slice(-750))
    await p.screenshot({path:__dirname+'/debug-'+screens.indexOf(p)+'.png'})
  }
  throw e
 } finally{await browser.close()}
}
async function issue(p,service,sizes,read,page){
 await tap(p,'冻结内容并试走')
 await wait(p,'按买家路径试走')
 await shot(p,service?'trial-list-service':'trial-list')
 const paths=['圆环 · 查型号','横条 · 查型号','面板无法辨认','已查仍亮']
 for(const [i,label] of paths.entries()) {
   await tap(p,label)
   await wait(p,'私下试走')
   if(i===0&&!service){
     await tap(p,'横条')
     await wait(p,'重新试走')
     assert(!await control(p,'确认此项通过').isVisible())
     await shot(p,'wrong-trial')
     await tap(p,'重新试走')
   }
   if(i===1&&!service){await wait(p,'横条');await shot(p,'trial',sizes)}
   if(i<2){
     await tap(p,i===0?'圆环':'横条')
     await p.locator('.partmark').waitFor()
     assert((await p.locator('.partmark').innerText()).includes(i===0?'Q7-A':'Q7-B'))
   } else if (i===2)await tap(p,'都不像，或看不清')
   else {await tap(p,'换过了，提示还亮');await tap(p,'查过了，还是亮')}
   await wait(p,'确认此项通过')
   await shot(p,(service?'service':'fit')+'-end-'+i)
   await tap(p,'确认此项通过')
   await wait(p,'按买家路径试走')
   await wait(p,'已通过 '+(i+1)+' / 4')
 }
 await tap(p,'查看并授权发布')
 const form=p.locator('.studio-page')
 await form.getByLabel('厂家授权人').fill('隔离测试签发人')
 await form.getByLabel('授权凭据编号（选填）').fill(service?'测试售后签发':'测试适配签发')
 await form.getByRole('checkbox').check()
 await shot(p,service?'sign-service':'sign-fit')
 await form.getByRole('button',{name:'授权发布',exact:true}).click()
 await wait(p,'返回产品总览')
 await p.waitForTimeout(700)
 await shot(p,service?'history-service':'history')
 const state=await read(p)
 const ans=state.online.find(r=>r.variant==='横条')
 assert.equal(!!ans.service,service)
 assert.equal(state.online.find(r=>r.variant==='圆环').marking,'Q7-A')
 console.log('已签发',state.online.map(r=>[r.variant,r.rev,r.marking,!!r.service]))
 const buyer=await page()
 const link=await p.getByRole('link',{name:'回读买家页面'}).getAttribute('href')
 assert.equal(link,front+'/g/'+model)
 await buyer.goto(link)
 await tap(buyer,'查滤芯型号')
 await tap(buyer,'横条')
 await buyer.locator('.partmark').waitFor()
 const actual=await buyer.locator('body').innerText()
 console.log('买家端原入口',buyer.url(),actual)
 assert(actual.includes('Q7-B'))
 assert.equal(actual.includes('专业人员'),service)
 await shot(buyer,service?'with-service':'fit-only',[390])
 const verified=await buyer.request.get(origin+'/api/h5/models/'+model+'/published?entry='+model+'&target=lookup&lang=zh&variant='+encodeURIComponent('横条'))
 const bundle=await verified.json()
 assert(bundle.support_proof&&bundle.variant==='横条')
 await buyer.close()
 const cs=await page('cs')
 const query=new URLSearchParams(Object.fromEntries(['entry_code','lang','pack','spec','event_id','variant'].map(k=>[k,bundle[k]])))
 const res=await cs.request.get(admin+'/api/merchant/support/products/'+model+'?'+query,{headers:{...cs.headers,'X-Guide-Proof':bundle.support_proof}})
 const payload=await res.json()
 console.log('客服答复',res.status(),payload.reply)
 assert.equal(res.status(),200)
 assert(payload.reply.includes('Q7-B'))
 assert.equal(payload.reply.includes('专业人员'),service)
 await cs.close()
}
run().catch(e=>{console.error(e);process.exitCode=1})
