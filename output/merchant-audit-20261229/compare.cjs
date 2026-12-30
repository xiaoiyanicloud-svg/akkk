// 每个买家问题都在新上下文单独问，区分同一问题的首轮与连续问答。
module.exports=async({who,lab,load,say,txt,wait,click,seen,net,page,shot,desk,guides,assert})=>{
 const {href}=load(who+'-published')
 const questions=['机身能用湿巾擦拭吗','我家的猫是什么颜色','换过了灯还亮','能免费补发吗','查看换芯提示','少一张说明卡怎么办']
 const ask=async(p,kind,q,i,send)=>{
   const next=net(p,'/ai-assist')
   await send()
   const r=await next,o=await r.json(),v=r.request().postDataJSON();await wait(p,320)
   say(kind,{q,status:r.status(),result:o.result,reason:o.reason,mode:v.mode,event:v.event_id,fields:Object.keys(v),actions:o.actions?.map(x=>x.type),answer:o.answer?.slice(0,90)})
   if(i<4)await shot(p,'67-'+kind+'-'+i,[kind==='fresh'?390:600])
 }
 for(const [i,q] of questions.entries()){
   const p=await page('fresh',390,false)
   await p.goto(href);await p.locator('.chapter').first().waitFor()
   await click(p,'AI助手');await wait(p)
   const input=p.locator('input[name=question],textarea[name=question],input[placeholder*="问"]').first()
   await input.fill(q)
   await ask(p,'fresh',q,i,()=>input.press('Enter'));await p.context().close()
 }
 const a=await page(who,1440)
 await guides(a);await click(a,'模拟买家提问')
 const entry=a.getByLabel('试问入口')
 await entry.locator('option').nth(1).waitFor({state:'attached'})
 await entry.selectOption({index:1});await a.getByLabel('试问语言').selectOption('zh')
 for(const [i,q] of questions.entries()){
   await a.getByPlaceholder('输入买家可能会问的问题').fill(q)
   await ask(a,'publictest',q,i,()=>click(a,'问小灵'))
 }
 const z=await page('offline',900,false)
 const data=require('node:fs').readFileSync(require('node:path').join(lab,'offline-view.html'),'utf-8')
 await z.setContent(data);await wait(z,350)
 const s=await txt(z)
 say('offline-view',{htmlIncludes:questions.filter(q=>data.includes(q)),visible:questions.filter(q=>s.includes(q)),text:s.slice(0,440)})
 await shot(z,'68-offline-view',desk)
}
