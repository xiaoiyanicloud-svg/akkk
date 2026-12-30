module.exports=async({A,B,H,d,who,file,store,load,say,txt,wait,el,click,seen,net,save,page,shot,desk,mobile,guides,put,inspect,assert})=>{
 const {href,receipt}=load(who+'-published')
 const p=await page('buyer',390,false)
 let events=[],errors=[]
 const home=async()=>{
   const pending=net(p,'/published','GET')
   await p.goto(href);await p.locator('.chapter').first().waitFor();await wait(p,220)
   const v=await (await pending).json()
   assert.equal(v.event_id,receipt.publication.event_id)
   return v
 }
 p.on('request',r=>{if(r.method()==='POST'&&/events|claims/.test(r.url()))events.push(r.postDataJSON().event_type||'claim')})
 const run=async(id,fn)=>{
   try{await home();await fn();await wait(p);say(id,(await txt(p)).slice(-310));await shot(p,id,[390])}
   catch(e){errors.push([id,String(e).slice(0,100),(await txt(p)).slice(-210)])}
 }
 const open=async(section,title)=>{
   await click(p,section);await wait(p)
   if(!await p.locator('.target-view').count())await p.locator('.ling-list .ling-row').filter({hasText:title}).first().click()
   await p.locator('.target-view').waitFor()
 }
 const go=async()=>{await p.locator('.target-view .ling-main:visible').first().click();await wait(p,400)}
 await run('40-manual',async()=>{await open('产品说明书','查看滤芯位置');assert((await txt(p)).includes('正面左下角'))})
 await run('41-unbox',async()=>{
   await open('安装教程','开箱清单')
   assert.equal(await p.locator('.check-line').count(),3)
   assert(await p.locator('.ling-main').first().isDisabled())
   await shot(p,'41-list',mobile)
   await p.locator('.check-line .ling-link').first().click()
   await click(p,'找到了，回到清单');await p.locator('.check-line .ling-row[aria-pressed=true]').first().waitFor();await wait(p,200)
   for(const row of await p.locator('.check-line .ling-row').all())if(await row.getAttribute('aria-pressed')==='false')await row.click()
   await go()
 })
 await run('42-use',async()=>{
   await open('使用教程','查看换芯提示')
   const main=p.locator('.target-view .ling-main').first()
   const h=await main.evaluate(e=>e.getBoundingClientRect().height);say('height',h);assert(h>=56)
   await p.context().setOffline(true)
   try{await go();await shot(p,'42-offline',[320]);say('offline',(await txt(p)).slice(-230))}
   finally{await p.context().setOffline(false)}
   await wait(p,550)
   if(await el(p,'重试').isVisible()){await click(p,'重试');await wait(p,300)}
   if((await txt(p)).includes('找到标有'))await go()
   await go()
   await p.locator('.results button').filter({hasText:'符合预期'}).click()
 })
 await run('43-failed',async()=>{
   await open('故障排查','换过了灯还亮')
   await p.locator('button').filter({hasText:/按说明试过/}).first().click()
   const field=p.getByLabel('给客服的话');await field.waitFor()
   const value=await field.inputValue();assert(value.includes('试过'))
   await field.fill(value+'（合成演练）');assert((await field.inputValue()).endsWith('（合成演练）'))
   await shot(p,'43-handoff',mobile)
 })
 await run('44-parts',async()=>{
   await click(p,'补件');await seen(p,'核对随箱物品');await shot(p,'44-check',mobile)
   await p.getByText(/其他补件/).first().click()
   await p.getByText(/没有找到/).first().click();await p.getByLabel('给客服的话').waitFor()
 })
 await run('45-service',async()=>{await click(p,'服务');await seen(p,'联系购买店铺')})
 for(const [i,q] of ['查看换芯提示','我已经试过了灯还亮','机身能用湿巾擦拭吗','少一张说明卡怎么办','能免费补发吗','客服电话是多少','开箱清单','是否可以维修强电'].entries()){
   await run('46-ai'+i,async()=>{
     await click(p,'AI助手');await wait(p)
     const box=p.locator('input[name=question],textarea[name=question],input[placeholder*="问"]').first()
     await box.fill(q)
     if(q.includes('强电')){await box.press('Enter');await seen(p,'请先停止操作');await p.goto(href);await seen(p,'刚才描述有误');return}
     const pend=net(p,'/ai-assist');await box.press('Enter')
     const r=await pend,a=await r.json()
     say('ask',{q,status:r.status(),result:a.result,reason:a.reason,actions:a.actions?.map(x=>x.type||x.kind),citation:a.citation?.title,answer:a.answer?.slice(0,125)})
   })
 }
 assert(!events.includes('claim'));say('buyer',{events,errors});assert.equal(errors.length,0)
}
