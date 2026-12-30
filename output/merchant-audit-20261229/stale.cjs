// 老页面先读目录，再停发。分别检查展开目录、进入操作、继续步骤、打开服务四个边界。
module.exports=async tools=>{
 const {B,who,load,store,say,txt,wait,el,click,seen,net,page,shot,desk,guides,assert}=tools
 assert.equal(who,'owner')
 const old=load('owner-published');assert.equal(old.receipt.publication.release_no,2)
 const p=await page(who,1440);await guides(p)
 const pages=[],requests=[]
 for(const role of ['existing','midstep','service-before']){
   const b=await page(role,390,false);pages.push(b)
   await b.goto(old.href);await b.locator('.chapter').first().waitFor()
   if(role==='midstep'){
     await click(b,'使用教程')
     await b.locator('.ling-list .ling-row').filter({hasText:'查看换芯提示'}).first().click()
     await b.locator('.target-view .ling-main').first().waitFor()
   }
   await wait(b,300)
   b.on('response',r=>{if(/\/api\/h5\//.test(r.url()))requests.push([role,new URL(r.url()).pathname.split('/').pop(),r.status()])})
 }
 await click(p,'版本记录');await seen(p,'暂停分发');await click(p,'暂停分发')
 await p.getByLabel('暂停原因').fill('合成演练，核对已打开页面是否停发')
 const task=net(p,'/suspensions');await click(p,'确认暂停')
 const r=await task;assert.equal(r.status(),200);await seen(p,'检查历史版本')
 const capture=async(b,id)=>{
   await wait(b,600)
   say('pause-'+id,{requests:[...requests],text:(await txt(b)).slice(0,325)})
   await shot(b,'75-'+id,[390])
 }
 const [a,b,c]=pages
 await click(a,'使用教程');await capture(a,'category')
 const link=a.locator('.ling-list .ling-row').filter({hasText:'查看换芯提示'}).first()
 if(await link.isVisible())await link.click()
 await capture(a,'open')
 const more=b.locator('.target-view .ling-main').first()
 if(await more.isVisible())await more.click()
 await capture(b,'next')
 if(await el(c,'服务').isVisible())await click(c,'服务')
 await capture(c,'service')
 await guides(p);await wait(p,350)
 await click(p,'维护本款指南');await seen(p,'逐项核准')
 await shot(p,'76-reuse',desk)
 await require('./publish.cjs')({...tools,current:p,prefix:'76',version:3})
 const cur=load('owner-published')
 say('same-approval-resume',{old:old.receipt.publication.event_id,new:cur.receipt.publication.event_id,same:old.href===cur.href})
 assert(old.href===cur.href&&old.receipt.publication.event_id!==cur.receipt.publication.event_id)
 await p.goto(B+'/stickers');await wait(p,900)
 const pack=p.getByRole('button',{name:/下载批量印刷包/})
 const previous=await pack.isEnabled()
 if(previous){
   const req=net(p,'/stickers/bulk');await pack.click()
   const res=await req
   say('old-sticker',{status:res.status(),blocked:!res.ok(),button:previous,detail:res.ok()?'':(await res.json()).detail})
 }else say('old-sticker',{button:false})
}
