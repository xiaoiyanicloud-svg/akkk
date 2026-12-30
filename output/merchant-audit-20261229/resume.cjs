module.exports=async tools=>{
 const {who,load,store,say,txt,wait,el,click,seen,net,page,shot,desk,guides,assert}=tools
 assert.equal(who,'manual')
 const p=await page(who,900)
 const old=load('manual-published')
 await guides(p);await click(p,'维护本款指南');await seen(p,'逐项核准')
 const row=p.locator('.check-item').filter({hasText:'提示图标'})
 await row.locator('button.lcell').click()
 if((await row.innerText()).includes('仅内部核对')){
   await click(p,'修改用途并重核');await seen(p,'存回初稿')
   const check=p.getByRole('checkbox',{name:/允许买家查看/})
   await check.check();await shot(p,'73-allow',desk)
   const req=net(p,'/guide-edit')
   await click(p,'存回初稿');const r=await req,v=await r.json()
   say('allow',{status:r.status(),detail:v.detail,revs:v.targets?.map(t=>[t.rev,t.visibility])})
   await seen(p,'逐项核准')
 }else await row.locator('button.lcell').click()
 await require('./publish.cjs')({...tools,current:p,prefix:'74',version:2,dropReceipt:true})
 const cur=load('manual-published')
 say('resumed',{old:old.receipt.publication.event_id,new:cur.receipt.publication.event_id,same:old.href===cur.href})
 assert(old.href===cur.href&&old.receipt.publication.event_id!==cur.receipt.publication.event_id)
}
