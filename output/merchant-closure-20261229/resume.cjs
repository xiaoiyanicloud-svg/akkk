module.exports=async tools=>{
 const {B,d,who,login,say,store,txt,wait,click,seen,net,page,shot,desk,assert}=tools
 const p=await page(who,600,false)
 p.setDefaultTimeout(14000)
 await login(p,who,d.seller,'/guides')
 await seen(p,'维护本款指南')
 const pinned=[]
 p.on('request',r=>{if(r.url().includes('/sources?'))pinned.push(...new URL(r.url()).searchParams.getAll('version_id'))})
 const read=net(p,'/guide-draft','GET')
 await click(p,'维护本款指南')
 const draft=await (await read).json()
 store(who+'-draft',draft)
 await seen(p,'逐项核准')
 const target=draft.targets[0]
 assert(pinned.includes(draft.image_sources[target.photo_id]))
 const open=p.locator('.check-item button.lcell').first()
 await open.click()
 const img=p.locator('.review-pictures img').first()
 await img.waitFor()
 await wait(p,260)
 assert(await img.evaluate(i=>i.naturalWidth>0))
 say('pinned',{target:target.title,needed:pinned.length,found:true,model:draft.model_code})
 await shot(p,'41-pinned',desk)
 await open.click()
 await require('./publish.cjs')({...tools,current:p,prefix:'42',code:draft.model_code,resumeAfter:1})
 const result=tools.load(who+'-public1')
 assert.equal(result.directory.targets.length,1)
 assert(result.directory.targets[0].photo_url||result.directory.targets[0].steps[0].photo_url)
}
