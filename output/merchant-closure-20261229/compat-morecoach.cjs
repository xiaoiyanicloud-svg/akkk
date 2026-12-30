module.exports=async({A,B,H,d,page,txt,el,click,net,login,wait,seen,picture,assert})=>{
 const p=await login('owner')
 const desk=async (id='CQ-07A')=>{
    await p.goto(B+'/guides?product='+id);await seen(p,'辅导整理')
 }
 const box=p.locator('[role=dialog]:visible').last()
 const hints=async(root=box)=>{
    console.log(await root.locator('button:visible, input:visible,textarea:visible,select:visible').evaluateAll(bs=>bs.map(b=>b.tagName==='SELECT'?'选项数'+b.length:b.placeholder||b.title||b.ariaLabel||b.innerText.trim().slice(0,15)||b.type).filter(Boolean).join(' · ').slice(0,290)))
 }
 const out=async(root=box,n=230)=>console.log((await root.innerText()).replace(/\s+/g,' ').slice(0,n))
  const doIt=async(t,tail,method='POST',expected=200)=>{
  const [res]=await Promise.all([typeof tail==='string'?net(p,tail,method):p.waitForResponse(r=>r.request().method()===method&&tail.test(r.url())),typeof t==='string'?click(p,t):t.click()])
  console.log(method,typeof t==='string'?t:'操作',res.status())
  assert.equal(res.status(),expected)
  return res.json()
 }
 const role=(name)=>p.getByRole('button',{name}).first()
 const [workspace]=await Promise.all([net(p,'/workspace','GET'),desk()])
 const item=(await workspace.json()).products.find(x=>x.model_code==='CQ-07A')
 const pub=async()=>{
   const response=await p.request.get(A+'/api/h5/models/'+item.id+'/published?entry='+encodeURIComponent(item.channels[0].short_code))
   assert.equal(response.status(),200)
   return response.json()
 }
 const before=await pub()
 assert(before.event_id)
 await click(p,'辅导整理');await box.waitFor()
 await seen(p,'打开收件箱')
 const retry=async(t,tail,field)=>{
   const match=path=>path.pathname.endsWith(tail)
   const captured=[]
   const listen=async route=>{
     const req=route.request()
     if(req.method()!=='POST')return route.continue()
     const res=await route.fetch()
     captured.push({key:req.postDataJSON()[field],status:res.status()})
     if(captured.length===1)return route.abort('connectionreset')
     return route.fulfill({response:res})
   }
   await p.route(match,listen)
   await Promise.all([p.waitForEvent('requestfailed',r=>r.url().endsWith(tail)),click(p,t)])
   await box.locator('[role=alert]:visible').first().waitFor()
   const reply=await doIt(t,tail)
   await p.unroute(match,listen)
   assert.deepEqual(captured.map(b=>b.status),[200,200]);assert(captured[0].key)
   assert.equal(captured[0].key,captured[1].key)
   console.log(t,'丢回执重试同键 200，200')
   return reply
 }
 await box.getByRole('checkbox').first().check()
 const sources=box.getByRole('combobox').first()
 await sources.waitFor()
 const files=await sources.locator('option').allTextContents()
 console.log(files)
 await sources.selectOption({index:files.findIndex(f=>f.includes('可编辑说明书'))})
 assert.equal(await box.getByRole('combobox').nth(1).inputValue(),'offline_rule')
 assert(await box.locator('option[value="live_llm"]').isDisabled())
 const result=await retry('创建并处理首段','/extractions','run_id')
 assert.equal(result.candidates.length,1);assert.equal(result.coverage.unread_units,0)
 assert.equal(result.coach.model_code,'CQ-07A');assert.deepEqual(result.already_sent_ranges,[])
 await box.getByText(/正文第 1 段/).first().waitFor()
 await picture(p,'coachfile',[600,900])
 assert.equal(await box.locator('.run-item').count(),1)
 const choose=box.getByRole('checkbox').last()
 assert(!await choose.isChecked());await choose.check()
 const adopted=await retry('采用选中（1）','/adopt','request_key')
 assert.equal(adopted.adopted_count,1)
 assert(adopted.change_result.idempotent_replay)
 const [work]=await Promise.all([net(p,'/work','GET'),click(p,'查看买家任务私稿')])
 assert.equal(work.status(),200)
 await box.getByText('机型铭牌 CQ-07A',{exact:true}).waitFor()
 await box.getByText('核准 0/2',{exact:true}).waitFor()
 assert.equal((await work.json()).items.filter(i=>i.item_kind==='identity').length,1)
 const after=await pub()
 assert.equal(after.event_id,before.event_id)
 assert.deepEqual(after.directory,before.directory)
 console.log('草稿采用前后公开版本和目录相同')
 await picture(p,'coachwork',[600,900])
}
