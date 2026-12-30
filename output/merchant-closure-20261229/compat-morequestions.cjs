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
 await desk()
 const enter=async()=>{await click(p,'辅导整理');await box.getByRole('checkbox').first().waitFor()}
 await enter()
 await click(p,'打开收件箱')
 const upload=net(p,'/sources')
 const text=['CQ-01','CQ-02','CQ-03','CQ-04','CQ-05','CQ-07A'].map(m=>'型号：'+m).join('\n')+'\n'+'人工核对长文分段。\n'.repeat(2100)+'\n型号：CQ-07A'
 await box.locator('input[type=file]').first().setInputFiles({name:'辅导六款.txt',mimeType:'text/plain',buffer:Buffer.from(text)})
 assert.equal((await upload).status(),200)
 await wait(p,550)
 await p.getByRole('button',{name:'关闭收件箱'}).click()
 await enter()
 await box.getByRole('checkbox').first().check()
 const sources=box.getByRole('combobox').first()
 const files=await sources.locator('option').allTextContents()
 const index=files.findIndex(f=>f.includes('辅导六款'))
 assert(index>0)
 await sources.selectOption({index})
 const run=await doIt('创建并处理首段','/extractions')
 assert(run.coverage.unread_units>0)
 assert.equal(run.next_question.options.filter(x=>x.key.startsWith('pick:')).length,6)
 assert(!run.candidates.some(c=>c.adoptable))
 const sixth=box.locator('.opt-btn').filter({hasText:'CQ-07A'})
 await sixth.scrollIntoViewIfNeeded()
 await picture(p,'sixmodels',[600,900])
 const choice=await doIt(sixth,'/answers')
 assert.equal(choice.coach.model_code,'CQ-07A')
 const done=await doIt('继续处理剩余区间','/continue')
 assert.equal(done.coverage.unread_units,0)
 assert.equal(done.coverage.covered_units,text.length)
 assert(done.candidates.length&&done.candidates.every(c=>c.proposed_value.model_code==='CQ-07A'))
 const reread=await doIt(box.locator('button.run-item').first(),'/extractions/'+run.run_id,'GET')
 assert.equal(reread.coach.model_code,'CQ-07A')
 console.log('第六款，原始字符与去重覆盖',text.length,done.coverage.covered_units)
 await picture(p,'chunk',[600,900])
}
