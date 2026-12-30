module.exports=async tools=>{
 const {B,who,load,say,txt,wait,click,seen,page,shot,desk,guides,assert}=tools
 const old=load(who+'-published')
 assert.equal(old.receipt.publication.release_no,2)
 const p=await page(who,900)
 await guides(p)
 await click(p,'维护本款指南');await seen(p,'逐项核准')
 await shot(p,'76-reuse',desk)
 await require('./publish.cjs')({...tools,current:p,prefix:'76',version:3})
 const cur=load(who+'-published')
 assert(old.href===cur.href&&old.receipt.publication.event_id!==cur.receipt.publication.event_id)
 const live=load(who+'-public3')
 assert.equal(live.release_no,3)
 assert.equal(live.directory.targets.length,4)
 assert(live.directory.device_url)
 assert(!JSON.stringify(live).includes('全部免费补发')&&!JSON.stringify(live).includes('正面右上角'))
 assert(live.support_contact.email==='desk@example.test')
 say('reactivate',{version:live.release_no,event:live.event_id,sameEntry:true,trials:cur.receipt.publication.check_ids?.length})
}
