module.exports=async({B,who,load,say,txt,wait,el,click,seen,net,page,shot,desk,mobile,guides,assert})=>{
 const p=await page(who,600),q=await page(who,600),{href,receipt}=load(who+'-published')
 const form=async w=>{
   await guides(w);await click(w,'编辑')
   await w.getByLabel('服务时间').waitFor()
   assert.equal(await w.locator('form select').filter({hasText:'原订单'}).count(),1)
 }
 await form(p);await form(q)
 const patch=async(w,hours,state)=>{
   await w.getByLabel('服务时间').fill(hours)
   const req=net(w,'/support-contact','PATCH');await click(w,'保存服务联系')
   const r=await req;assert.equal(r.status(),state)
   await wait(w,350)
   return r
 }
 await patch(p,'本款配件全部免费补发',422)
 await shot(p,'43-rejected',[600])
 await p.getByLabel('服务邮箱').fill('desk@example.test')
 await p.getByLabel('联络提示').selectOption({index:1})
 await patch(p,'工作日 9:00-18:00',200)
 await patch(q,'周末 9:00-11:00',409)
 assert.equal(await q.getByLabel('服务时间').inputValue(),'周末 9:00-11:00')
 assert(await el(q,'保存服务联系').isDisabled())
 await shot(q,'44-concurrent',desk);await click(q,'重新读取最新联系方式')
 await q.getByText(/已载入最新内容/).waitFor()
 assert.equal(await q.getByLabel('服务邮箱').inputValue(),'desk@example.test')
 assert.equal(await q.getByLabel('服务时间').inputValue(),'工作日 9:00-18:00')
 const b=await page('service',390,false)
 const read=net(b,'/published','GET')
 await b.goto(href);await b.locator('.chapter').first().waitFor()
 const live=await (await read).json()
 assert.equal(live.event_id,receipt.publication.event_id)
 assert.equal(live.support_contact.email,'desk@example.test')
 await click(b,'服务');await b.getByText(/desk@example\.test/).first().waitFor()
 assert(!(await txt(b)).includes('全部免费补发'))
 await shot(b,'45-live',mobile)
 say('contact',{invalid:422,saved:200,stale:409,version:live.release_no,correctService:true,oldInputKept:true})
}
