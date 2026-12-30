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

 for(const t of ['辅导整理','编辑买家任务','其他任务发布']){
  await desk()
  await click(p,t);await box.waitFor();await wait(p,720)
  console.log(t)
  await hints()
  await out(box,145)
 }
 await p.goto(B+'/')
 await wait(p,780)
 console.log('核销');await hints(p)
 await p.goto(B+'/dashboard')
 await wait(p,780)
 console.log('看板');await hints(p)

}
