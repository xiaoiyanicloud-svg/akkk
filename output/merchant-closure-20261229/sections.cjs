module.exports=async({B,who,load,say,txt,wait,click,seen,net,page,shot,desk,assert})=>{
 const p=await page(who,600)
 p.setDefaultTimeout(14000)
 const version=load(who+'-published').receipt.publication.release_no
 const live=load(who+'-public'+version)
 const spot=p.getByRole('article',{name:'买家看到的内容'})
 let events=0
 p.on('request',r=>{if(r.url().endsWith('/events'))events++})
 await p.goto(B+'/guides');await seen(p,'维护本款指南');await wait(p,400)
 const categories={manual:'manual',operation:'use',installation:'install',troubleshooting:'fault'}
 for(const [key,cat] of Object.entries(categories)){
  const target=live.directory.targets.find(t=>t.category===cat)
  await p.getByLabel('指南目录').selectOption(key)
  await spot.getByText(/买家画面/).waitFor()
  const info=await spot.innerText()
  assert(info.includes(target.title)&&info.includes('第 '+target.rev+' 稿'))
  const images=await spot.locator('img').count()
  let pages=0
  while(true){
   pages++
   await shot(p,'32-'+version+'-'+key+'-'+pages,pages===1?desk:[600,900])
   if(!await spot.getByText('下一屏',{exact:true}).count())break
   const check=net(p,'/published','GET')
   await spot.getByText('下一屏',{exact:true}).click()
   assert.equal((await check).status(),200);await wait(p)
   assert(pages<6)
  }
  say('official-section',{version,key,rev:target.rev,pages,images})
  if(key==='operation'){
    await p.context().setOffline(true);await spot.getByText(/网络已断开/).waitFor()
    assert(!await spot.locator('.buyer-preview').count())
    await shot(p,'32-offline',[600])
    await p.context().setOffline(false)
    await spot.getByRole('button',{name:'重新核实'}).click();await spot.getByText(/买家画面/).waitFor()
  }
 }
 assert.equal(events,0);say('preview-events',events)
}
