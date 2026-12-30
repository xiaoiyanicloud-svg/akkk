module.exports=async({lab,who,load,say,txt,wait,page,shot,desk,assert})=>{
 const z=await page('offline-local',900,false)
 const name=who==='revise'?'offline'+load('revise-published').receipt.publication.release_no:who
 const root=require('node:path').resolve(lab,'unpack-'+name),url=require('node:url').pathToFileURL(root+'/').href
 await z.route('file://**',r=>r.request().url().startsWith(url)?r.continue():r.abort())
 await z.context().setOffline(true)
 const remote=[],problems=[]
 z.on('pageerror',err=>problems.push(err.message))
 z.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.method())})
 await z.goto(url+'index.html');await wait(z,350)
 const s=await txt(z),images=await z.locator('img').evaluateAll(ns=>ns.map(n=>n.naturalWidth>0))
 const data=load('unpack-'+name+'/data'),m=data.models[0]
 assert(s.includes('导出时点'));assert.deepEqual(remote,[]);assert.deepEqual(problems,[])
 if(name==='stopped'){
  assert.equal(m.availability,'unavailable');assert(!m.published_v1&&!m.stickers&&!m.batches.length)
  assert(s.includes('没有可用的正式版')&&!s.includes('滤芯位置')&&!s.includes('左下角'));assert(!images.length)
 }else{
  const live=load(who+'-public'+m.published_v1.release_no)
  assert.equal(live.event_id,m.published_v1.event_id)
  const titles=live.directory.targets.map(t=>t.title)
  const details=live.directory.targets.flatMap(t=>t.steps.flatMap(st=>[st.instruction,st.expected_result,st.location].filter(Boolean)))
  const missing=titles.concat(details).filter(t=>!s.includes(t))
  say('local-view',{name,titles,missing,images,event:live.event_id,bytes:s.length,remote})
  assert.deepEqual(missing,[]);assert.deepEqual(images,[true,true])
  if(who==='revise'){
   assert.equal(titles.length,4);assert(s.includes('需要联网核实权限'))
   if(name==='offline2')assert(s.includes('左下角')&&!s.includes('右上角'))
  }
  if(who==='amazon')assert(s.includes('亚马逊原订单')&&!/https?:|微信|@|免费补/.test(s))
 }
 await shot(z,'67-'+name,desk)
 await z.evaluate(()=>window.scrollTo(0,document.body.scrollHeight));await shot(z,'67-'+name+'-end',[600,900])
}
