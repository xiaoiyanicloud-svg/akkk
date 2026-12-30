// 先在多个端打开，再由另一个负责人窗口暂停本地合成店铺。各端独立断言第一次动作。
module.exports=async({B,who,load,store,say,txt,wait,el,click,seen,net,page,shot,desk,mobile,guides,assert})=>{
 assert.equal(who,'revise')
 const old=load(who+'-published');assert.equal(old.receipt.publication.release_no,2)
 const p=await page(who,1440);await guides(p)
 const staff=await page(who,600);await guides(staff)
 await staff.getByLabel('指南目录').selectOption('operation')
 await staff.getByText(/买家画面/).waitFor()
 const pages=[],requests=[]
 for(const role of ['existing','category','midstep','service-before','parts-before','assistant-before']){
   const b=await page(role,390,false);pages.push(b)
   await b.goto(old.href);await b.locator('.chapter').first().waitFor()
   if(['midstep','category'].includes(role)){
     await click(b,'使用教程')
     await b.locator('.ling-list .ling-row').filter({hasText:'查看换芯提示'}).first().waitFor()
   }
   if(role==='midstep'){
     await b.locator('.ling-list .ling-row').filter({hasText:'查看换芯提示'}).first().click()
     await b.locator('.target-view .ling-main').first().waitFor()
   }
   await wait(b,220)
   b.on('response',r=>{if(/\/api\/h5\//.test(r.url()))requests.push([role,new URL(r.url()).pathname.split('/').pop(),r.status()])})
 }
 await click(p,'版本记录');await seen(p,'暂停分发');await click(p,'暂停分发')
 await p.getByLabel('暂停原因').fill('合成演练，核对已打开页面是否停发')
 const task=net(p,'/suspensions');await click(p,'确认暂停')
 const r=await task;assert.equal(r.status(),200);await seen(p,'检查历史版本')
 await shot(p,'75-suspend',desk)
 const statuses=[]
 const capture=async(b,id,action)=>{
   const start=requests.length
   await action();await wait(b,570)
   const after=await txt(b)
   say('pause-'+id,{requests:requests.slice(start),text:after.slice(0,275)})
   await shot(b,'75-'+id,[390])
   statuses.push([id,requests.slice(start).some(v=>[403,409,410,423].includes(v[2])) &&
      !/找到标有|观察该处|符合预期/.test(after) && !(await b.locator('.target-view').count())])
 }
 const [a,b,c,d,e,f]=pages
 await capture(a,'category',()=>click(a,'使用教程'))
 await capture(b,'open',()=>b.locator('.ling-list .ling-row').filter({hasText:'查看换芯提示'}).first().click())
 await capture(c,'next',()=>c.locator('.target-view .ling-main').first().click())
 for(const [w,tab,id] of [[d,'服务','service'],[e,'补件','parts'],[f,'AI助手','ask']])await capture(w,id,()=>click(w,tab))
 await click(staff,'下一屏')
 await staff.getByText(/已收起原画面/).waitFor();assert(!await staff.locator('.buyer-preview').count())
 await shot(staff,'75-merchant',desk)
 const fresh=await page('stopped',390,false)
 await fresh.goto(old.href);await wait(fresh,950);assert(!await fresh.locator('.chapter').count())
 await shot(fresh,'75-new',mobile)
 say('stopped',{statuses,ownerClosed:true,newReader:(await txt(fresh)).slice(0,150)})
 assert(statuses.every(x=>x[1]))
}
