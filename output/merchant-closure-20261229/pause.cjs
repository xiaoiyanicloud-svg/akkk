// 只在合成的手动建档店停发，原码保留。新签前必须复走。
module.exports=async tools=>{
 const {B,H,who,load,store,say,txt,wait,el,click,seen,net,page,shot,desk,mobile,guides,assert}=tools
 assert.equal(who,'manual')
 const {href,receipt}=load('manual-published')
 const p=await page(who,1440);await guides(p)
 const live=await page('manualReader',390,false)
 await live.goto(href)
 await live.locator('.chapter').first().waitFor()
 await click(p,'版本记录');await wait(p,450)
 await shot(p,'69-version',desk)
 if(await el(p,'暂停分发').isVisible()&&!await el(p,'检查历史版本').isVisible()){
   await click(p,'暂停分发');await p.getByLabel('暂停原因').fill('演练停发，核对说明卡来源')
   const task=net(p,'/suspensions')
   await click(p,'确认暂停')
   const res=await task
   say('suspend',{status:res.status(),event:receipt.publication.event_id})
   assert.equal(res.status(),200)
 }
 await seen(p,'检查历史版本');await wait(p,440)
 await shot(p,'70-suspended',desk)
 try{await live.locator('.chapter').first().click({timeout:1400})}catch{}
 await wait(live,650);say('existing-screen',(await txt(live)).slice(0,300));await shot(live,'70-existing',[390])
 const b=await page('newReader',390,false)
 const responses=[]
 b.on('response',r=>{if(/\/g\/|\/api\/h5\//.test(r.url()))responses.push([new URL(r.url()).pathname.replace(/g-[0-9a-z]+/g,'*'),r.status()])})
 await b.goto(href);await wait(b,1250);await shot(b,'70-locked',mobile)
 say('paused-buyer',{responses,text:(await txt(b)).slice(0,320)})
 await click(p,'检查历史版本');await seen(p,'复制为新私稿');await wait(p,370)
 const restore=el(p,'复制为新私稿')
 await restore.scrollIntoViewIfNeeded();await shot(p,'71-restore',desk)
 const post=net(p,'/restorations');await restore.click()
 const r=await post,a=await r.json()
 assert.equal(r.status(),200);say('restore',{status:r.status(),keys:Object.keys(a),detail:a.detail})
 await wait(p,700);await shot(p,'71-restored',[900])
 await b.goto(href);await wait(b,900)
 say('restored-buyer',(await txt(b)).slice(0,320))
 await guides(p);await wait(p,500);await shot(p,'72-post-copy',desk)
 say('after-copy',(await txt(p)).slice(0,680))
 const check=net(p,'/guide-draft','GET')
 await click(p,'维护本款指南');await wait(p,650)
 const draft=await (await check).json()
 assert(draft.targets.length&&draft.targets.every(t=>!t.online&&!t.approved&&!t.visibility.length))
 assert(!await b.locator('.chapter').count())
 say('restored-draft',{revision:draft.revision,items:draft.targets.length,private:true,approval:false,online:false})
 say('after-copy-edit',(await txt(p)).slice(-620))
 await shot(p,'72-recheck',desk)
}
