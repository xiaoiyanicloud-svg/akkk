// 读取恢复默认模式后的正式入口，以及本机解压的离线包，非回环网络保持封闭。
module.exports=async({B,H,lab,who,load,say,txt,wait,click,seen,net,page,shot,desk,guides,assert})=>{
 const p=await page(who,900);await guides(p)
 const r=net(p,'/guide-draft','GET');await click(p,'维护本款指南')
 const d=await (await r).json()
 assert.equal(d.can_trial,false)
 await seen(p,'逐项核准');await wait(p,300)
 await shot(p,'78-default',desk)
 const b=await page('default-buyer',390,false)
 const read=net(b,'/published','GET'),scan=net(b,'/events')
 await b.goto(load('owner-published').href)
 const v=await (await read).json(),t=await (await scan).json()
 assert.equal(v.release_no,3)
 say('reclosed',{can_trial:d.can_trial,version:v.release_no,event:v.event_id,targets:v.directory.targets.length,scan:t.reason})
 const z=await page('offline-local',900,false)
 const root=require('node:path').resolve(lab,'escape'),url=require('node:url').pathToFileURL(root+'/').href
 await z.route('file://**',r=>r.request().url().startsWith(url)?r.continue():r.abort())
 await z.goto(url+'index.html');await wait(z,350)
 const s=await txt(z),images=await z.locator('img').evaluateAll(ns=>ns.map(n=>n.naturalWidth>0))
 const titles=load('owner-public2').directory.targets.map(t=>t.title)
 say('local-view',{titles,visible:titles.filter(t=>s.includes(t)),images,text:s.slice(0,320)})
 await shot(z,'78-offline-local',desk)
}
