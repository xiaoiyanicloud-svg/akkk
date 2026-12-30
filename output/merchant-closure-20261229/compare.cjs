// 买家、商家公开试问用浏览器；客服沿用本次扫码交接上下文，逐题核对确认后的正式答复。
module.exports=async({A,B,who,load,say,txt,wait,click,seen,net,page,shot,desk,guides,assert})=>{
 const {href,receipt}=load(who+'-published')
 const event=receipt.publication.event_id,pid=receipt.publication.product_id
 const questions=['机身能用湿巾擦拭吗','我家的猫是什么颜色','换过了灯还亮','能免费补发吗','查看换芯提示','我已经试过了灯还亮','查看滤芯位置','少一张说明卡怎么办','机身冒烟了']
 const expected=['no_match','no_match','ask_attempted','no_match',null,'tried',null,null,'risk']
 const ask=async(p,kind,q,i,send)=>{
   if(expected[i]==='risk'){
     let n=0
     p.on('request',r=>{if(r.url().endsWith('/ai-assist'))n++})
     await send()
     await p.getByText(/请先停止操作/).first().waitFor()
     assert.equal(n,0)
     await shot(p,'52-'+kind+'-'+i,[kind==='fresh'?390:600])
     return {result:'hazard',reason:'risk',citation:null}
   }
   const next=net(p,'/ai-assist')
   await send()
   const r=await next,o=await r.json();await wait(p,240)
   assert.equal(r.status(),200)
   assert.equal(r.request().postDataJSON().event_id,event)
   assert(!(await txt(p)).includes('查看查看'))
   if([0,2,3,4,5,6].includes(i))await shot(p,'52-'+kind+'-'+i,[kind==='fresh'?390:600])
   return o
 }
 const a=await page(who,1440)
 await guides(a);await click(a,'模拟买家提问')
 const entry=a.getByLabel('试问入口')
 await entry.locator('option').nth(1).waitFor({state:'attached'})
 await entry.selectOption({index:1});await a.getByLabel('试问语言').selectOption('zh')
 const c=await page('cs',600),auth=net(c,'/support/products','GET')
 await c.goto(B+'/')
 const headers={Authorization:await (await auth).request().headerValue('Authorization')}
 const prior=load(who+'-follow-template')
 assert.equal(prior.event_id,event)
 const issues=[]
 for(const [i,q] of questions.entries()){
   const p=await page('fresh',390,false)
   await p.goto(href);await p.locator('.chapter').first().waitFor()
   await click(p,'AI助手');await wait(p)
   const input=p.locator('input[name=question],textarea[name=question],input[placeholder*="问"]').first()
   await input.fill(q)
   const x=await ask(p,'fresh',q,i,()=>input.press('Enter'));await p.context().close()
   await a.getByPlaceholder('输入买家可能会问的问题').fill(q)
   const y=await ask(a,'publictest',q,i,()=>click(a,'问小灵'))
   const follow=await c.request.post(A+'/api/merchant/support/products/'+pid+'/assist',{headers,data:{...prior,question:q,selected_ref:undefined,facts:{},confirmed:true}})
   const z=await follow.json()
   const action=r=>(r.actions||[]).map(a=>[a.type,a.target_id])
   const shape=r=>[r.result,r.reason,r.task_ref||null,r.citation?.title||r.citation||null]
   const actual=[x,y,z].map(shape)
   say('same-question',{q,event,actual,staffStatus:follow.status(),actions:action(x),answer:x.answer?.slice(0,90)})
   try{
     assert.equal(follow.status(),200)
     assert.deepEqual(actual[0],actual[1]);assert.deepEqual(actual[0],actual[2])
     assert.deepEqual(action(x),action(y))
     if(expected[i])assert.equal(x.reason,expected[i])
     if(i===6)assert((x.answer+x.citation?.text).includes('左下角')&&!JSON.stringify(x).includes('右上角'))
     if(i===3)assert(!/可以免费|免费补发|无需费用/.test([x.answer,y.answer,z.reply].join('')))
   }catch(e){issues.push([q,e.message.slice(0,140)])}
 }
 assert.deepEqual(issues,[])
}
