module.exports=async(tools)=>{
 const {A,B,H,d,who,file,store,load,say,txt,wait,el,click,seen,net,save,page,shot,desk,mobile,guides,put,inspect,assert}=tools
 let p=tools.current||await page(who,900)
 const prefix=tools.prefix||'13'
 const version=tools.version||1
 const code=tools.code||'CQ-07A'
 if(!tools.current){
   await p.goto(B+'/guides');await seen(p,'维护本款指南')
   await click(p,'维护本款指南')
 }
 await seen(p,'逐项核准');await wait(p)
 const rows=p.locator('.check-item')
 for(const row of await rows.all()){
   const s=await row.innerText()
   if(tools.select&&!s.includes(tools.select))continue
   if(s.includes('在用'))continue
   await row.locator('button.lcell').click()
   const c=row.getByRole('checkbox').first()
   await c.check();assert(await c.isChecked())
 }
 say('review',{picked:await p.locator('.check-item input[type=checkbox]:checked').count(),canSign:await p.getByText(/^(登记核准，)?进入试用$/).first().isEnabled()})
 await shot(p,prefix+'-review',[600,900])
 const freeze=net(p,'/candidates')
 await p.getByText(/^(登记核准，)?进入试用$/).first().click()
 const fr=await freeze,content=await fr.json()
 say('freeze',{status:fr.status(),detail:content.detail,keys:Object.keys(content)})
 if(fr.status()!==200){await shot(p,prefix+'-freeze-failed');throw Error('冻结未通过')}
 store('candidate-'+prefix,content)
 await seen(p,'核对发布范围')
 assert(await el(p,'核对发布范围').isDisabled())
 await shot(p,prefix+'-trials',desk)
 say('trials',await p.locator('button.lcell').allInnerTexts())
 let count=0
 const t0=Date.now()
 while(await el(p,'核对发布范围').isDisabled()){
   assert(++count<40)
   const target=p.locator('button.lcell').filter({hasNotText:'已通过'}).first()
   const name=(await target.innerText()).split('\n').slice(0,2).join(' ')
   const start=net(p,'/trial-sessions')
   await target.click();await seen(p,'重新试走')
   assert.equal((await start).status(),200)
   await wait(p,150)
   const body=await txt(p),handoff=body.includes('检查能否顺利交给店铺')
   if(count===1||count===2)await shot(p,prefix+'-walk'+count,[600])
   if(body.includes('私稿试问')){
     const q=p.getByLabel('试问内容')
     if(body.includes('缺少依据'))await q.fill('机身能用湿巾擦拭吗')
     else assert(await q.inputValue())
     await click(p,'试问小灵')
   }else if(handoff){
     if(await p.locator('.check-line .ling-link').count()){
       await p.locator('.check-line .ling-link').first().click()
       await click(p,'仍未找到，请店铺核实')
     }else{
       await p.locator('.target-view button').filter({hasText:/店铺协助|店铺核实|找客服|需要协助|店铺确认|不确定|仍未解决/}).first().click()
     }
   }else{
     for(let i=0;i<22;i++){
       for(const r of await p.locator('.check-line .ling-row[aria-pressed=false]').all())await r.click()
       if(i===1&&await p.locator('.check-line').count())await shot(p,prefix+'-checklist',[600])
       const ok=p.locator('.results button').filter({hasText:/符合预期|已看完/})
       if(await ok.count()){await ok.first().click();break}
       await p.locator('.target-view .ling-main').first().click()
       await wait(p,300)
     }
   }
   await seen(p,'确认此项通过')
   if(count===3)await shot(p,prefix+'-q',[600])
   const end=(await txt(p)).match(/已到人工核实|已得到有依据的答复|已确认查看结果/)?.[0]
   assert(end);say('trial',{count,name,end})
   await click(p,'确认此项通过');await seen(p,'核对发布范围')
   if(count===tools.resumeAfter){
     await p.context().close()
     p=await page(who,600,false)
     await tools.login(p,who,d.seller,'/guides')
     if(!p.url().endsWith('/guides'))await p.goto(B+'/guides')
     await seen(p,'继续试用')
     await shot(p,prefix+'-return',desk)
     const preview=net(p,'/preview','GET')
     await click(p,'继续试用')
     const small=await preview
     const compact=await small.json()
     assert(small.url().includes('compact=true'))
     const headers={Authorization:await small.request().headerValue('Authorization')}
     const full=await p.request.get(small.url().split('?')[0],{headers})
     assert.equal(full.status(),200)
     const normal=await full.json()
     assert.deepEqual(compact.required_trials,normal.required_trials)
     assert.deepEqual(compact.slices,normal.slices)
     assert.equal(compact.snapshot.snapshot_id,content.snapshot.snapshot_id)
     await seen(p,'核对发布范围')
     assert.equal(await p.locator('button.lcell').filter({hasText:'已通过'}).count(),count)
     const bytes={complete:(await full.body()).length,compact:(await small.body()).length}
     assert(bytes.compact<bytes.complete)
     say('cross-browser',{sameCandidate:true,retained:count,total:compact.required_trials.length,bytes,ms:Date.now()-t0})
     await shot(p,prefix+'-resumed',desk)
   }
 }
 say('passed',{count,seconds:(Date.now()-t0)/1000})
 await click(p,'核对发布范围')
 const submit=p.locator('form.lbox button.cmd.main')
 await p.getByLabel('授权依据').fill('纯本地合成演练第'+version+'版，不构成真实厂家授权')
 assert(await submit.isDisabled());await p.getByRole('checkbox',{name:/身份授权/}).check()
 await shot(p,prefix+'-sign',desk)
 let r,a
 if(tools.dropReceipt){
   let initial
   await p.route('**/publications',async route=>{
     if(route.request().method()!=='POST')return route.continue()
     const response=await route.fetch()
     initial=await response.json();assert.equal(response.status(),200)
     await route.abort('failed')
   },{times:1})
   await submit.click();await seen(p,'查询本次签发回执')
   await shot(p,prefix+'-pending',desk)
   const next=p.waitForResponse(v=>v.url().includes('/publications/receipts/'))
   await click(p,'查询本次签发回执')
   r=await next;const result=await r.json()
   a=result.publication?result:{publication:result}
   assert.equal(a.publication.event_id,initial.publication.event_id)
   say('lost-publish',{event:a.publication.event_id,same:true,status:r.status()})
 }else{
   const pending=net(p,'/publications');await submit.click()
   r=await pending;a=await r.json()
 }
 say('publish',{status:r.status(),event:a.publication?.event_id,version:a.publication?.release_no,detail:a.detail,keys:Object.keys(a)})
 assert.equal(r.status(),200);await seen(p,'打开买家入口')
 const href=await el(p,'打开买家入口').getAttribute('href')
 assert(href.startsWith(H+'/g/'))
 await shot(p,prefix+'-receipt',desk)
 store(who+'-published',{href,receipt:a})
 const buyer=await page('public',390,false)
 const formal=net(buyer,'/published','GET')
 await buyer.goto(href)
 const resp=await formal,v=await resp.json()
 await buyer.locator('.chapter').first().waitFor();await wait(buyer,500)
 say('live',{status:resp.status(),href,code,event:v.event_id,version:v.release_no,targets:v.directory?.targets?.length,text:(await txt(buyer)).slice(0,400)})
 store(who+'-public'+version,v)
 assert((await txt(buyer)).includes(code))
 await shot(buyer,prefix+'-buyer',mobile)
 await click(p,'模拟买家提问');await wait(p,600);await shot(p,prefix+'-probe',[600])
 say('probe',(await txt(p)).slice(-300));await save(p)
}
