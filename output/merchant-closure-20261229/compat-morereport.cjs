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

 await p.goto(B+'/stickers?tab=alert_compliance')
 await seen(p,'仅保存配置')
 const url=p.locator('input[type="url"]:visible').first()
 assert.equal((await url.inputValue()).trim(),'')
 await url.fill('http://127.0.0.1:1/fixture-unused')
 for(const expected of [false,true]){
    const feedback=await doIt('保存并发送测试消息','/webhook/test')
    assert.equal(feedback.delivered,expected)
    assert.equal(feedback.ok,expected)
    assert.equal(feedback.provider_message,expected?'进程内模拟通过':'进程内模拟失败')
    await p.getByText(new RegExp(feedback.provider_message)).first().waitFor()
    console.log('测试回执',feedback.ok,feedback.platform,feedback.provider_code)
    await picture(p,expected?'hookok':'hookfail',[600,900])
 }
 await p.reload();await seen(p,'仅保存配置');await wait(p,430)
 assert.equal(await url.inputValue(),'http://127.0.0.1:1/fixture-unused')
 await p.goto(B+'/dashboard')
 await role(/筛选与报表/).click()
 const report=await doIt(p.getByRole('button',{name:/推.*周报到群/}).filter({visible:true}).first(),'/report/push-weekly')
 assert.equal(report.delivered,true)
 assert.equal(report.platform,'wecom')
 assert(report.week_key)
 assert(report.report.markdown_body.length>32)
 console.log('模拟生成周报',report.week_key,'投递器为进程内桩')
 await p.goto(B+'/stickers?tab=alert_compliance')
 await seen(p,'仅保存配置');await wait(p,450)
 await url.fill('')
 await doIt('仅保存配置','/merchant/settings','PUT')
 await p.reload();await seen(p,'仅保存配置');await wait(p,450)
 assert.equal(await url.inputValue(),'')
 console.log('已清除演练地址，刷新后仍为空')
}
