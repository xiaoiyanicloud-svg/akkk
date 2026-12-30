module.exports=async({A,B,lab,who,load,txt,wait,click,net,page,shot,desk,say,assert})=>{
 const stopped=who==='stopped',role=stopped?'revise':who
 const p=await page(role,900)
 const pub=load(role+'-published').receipt.publication
 const name=stopped?'stopped':who==='revise'?'offline2':who
 let request
 p.on('request',r=>{if(r.method()==='POST'&&r.url().endsWith('/stickers/status'))request=r})
 await p.goto(B+'/stickers')
 await p.getByLabel('选择机型').selectOption(pub.product_id);await wait(p,900)
 const pack=p.getByRole('button',{name:/下载批量印刷包/})
 if(who==='revise'){
  await p.getByText(/60×40mm 外箱/).first().click();await wait(p,650)
  assert(request);assert(await pack.isDisabled())
  const old=load(who+'-sample1'),current=request.postDataJSON()
  assert(current.publication_id===pub.event_id&&current.publication_id!==old.publication_id)
  assert.equal(old.size,current.size);assert.equal(old.entry_code,current.entry_code)
  const reject=await p.request.post(A+'/api/v1/merchant/products/'+pub.product_id+'/stickers/bulk',{
    headers:{Authorization:await request.headerValue('Authorization')},data:{...current,publication_id:old.publication_id}})
  assert.equal(reject.status(),409)
  say('version-sample',{sameDesign:true,version:pub.release_no,buttonDisabled:true,oldPrint:reject.status()})
  await pack.scrollIntoViewIfNeeded();await shot(p,'68-changed-sample',desk)
 }
 if(stopped)assert(await pack.isDisabled())
 await click(p,'离线手册');await wait(p)
 if(who==='revise'){
   assert((await txt(p)).includes('当前发布记录已变'));await shot(p,'68-outdated',desk)
 }
 const next=p.waitForEvent('download',{timeout:20000}),stats=net(p,'/backup/status','GET')
 await p.getByRole('button',{name:/生成并下载最新离线/}).click()
 const download=await next
 await download.saveAs(require('node:path').join(lab,name+'.zip'))
 const a=await (await stats).json();await wait(p)
 const item=a.last_backup.inventory.find(i=>i.product_id===pub.product_id)
 if(stopped)assert.equal(item.availability,'unavailable')
 else assert.equal(item.event_id,pub.event_id)
 say('package',{name,status:item.availability,version:item.release_no,scopes:item.slices.map(s=>[s.channel,s.count,s.requires_online_media])})
 await shot(p,'68-'+name,desk)
}
