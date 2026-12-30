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

 const cs=await login('cs',d.cs,900)
 const ticket=async()=>{
    await cs.getByRole('button',{name:'查口令',exact:true}).click()
    const [r]=await Promise.all([net(cs,'/claims/summary','GET'),cs.getByRole('button',{name:/本店工单队列/}).click()])
    assert.equal(r.status(),200);const summary=await r.json()
    console.log('工单汇总',Object.keys(summary).join(','),Object.values(summary).filter(v=>typeof v==='number'))
    assert(Object.values(summary).some(n=>n===5))
    assert.equal(await cs.getByText('导出 CSV',{exact:true}).count(),0)
    await cs.getByLabel('本次核销口令').fill('A309')
    await cs.getByRole('button',{name:'查询',exact:true}).click()
    await click(cs,'实拍与备注')
    return cs.getByLabel('物流单号或备注')
 }
 const memo='演练回执，已核对物品，未发货'
 const input=await ticket();await input.fill(memo)
 const [remark]=await Promise.all([net(cs,'/claims/A309/remark','PATCH'),click(cs,'保存备注')])
 assert.equal(remark.status(),200)
 assert((await remark.text()).includes(memo))
 await cs.reload();assert.equal(await (await ticket()).inputValue(),memo)
 await picture(cs,'claimnote',[600,900])
 console.log('同一工单刷新仍有备注，未新增核销')
 await p.goto(B+'/dashboard')
 const enter=async()=>{await role(/筛选与报表/).click();return p.getByRole('button',{name:/退损/}).filter({visible:true}).first()}
 let cost=await enter();await cost.click()
 const field=p.locator('input[type=number]:visible').first()
 await field.fill('237')
 const [saved]=await Promise.all([net(p,'/merchant/settings','PATCH'),field.press('Enter')])
 assert.equal(saved.status(),200);assert((await saved.text()).includes('237'))
 await p.reload();cost=await enter();await cost.waitFor()
 assert.match(await cost.innerText(),/237/)
 await picture(p,'defaultcost',[600,900])
 console.log('负责人设置单台退损后刷新读回 237')
 const b=await page('buyer',390)
 const svg=await b.goto(H+'/api/h5/models/ro600/sticker.svg')
 assert.equal(svg.status(),200);assert.match(await svg.text(),/<svg/)
 await b.goto(H+'/s/ro600/unboxing?batch=RO-2026-CLIP&lang=zh')
 await b.getByText(/水龙头在台盆左侧/).first().click()
 await wait(b,480);await hints(b)
 if(await el(b,'查看安装步骤').count())await click(b,'查看安装步骤')
 await wait(b,550);await hints(b)
 if(!await el(b,'拍照核验接口').count()){
   await click(b,'目录')
   await wait(b,400);await hints(b)
   await b.getByRole('button').filter({hasText:/PE管|进水管|水管插入|接头/}).filter({visible:true}).last().click()
 }
 await click(b,'拍照核验接口')
 await wait(b,380);await hints(b)
 await b.locator('input[type=file]').last().setInputFiles(require('node:path').join(__dirname,'samples','整机.png'))
 const [inspected]=await Promise.all([net(b,'/step-inspect'),click(b,'提交 AI 视觉核验')])
 assert.equal(inspected.status(),200)
 const result=await inspected.json()
 console.log('关闭模型的本地核验',result.verdict,result.source)
 assert(['MANUAL_EVIDENCE','UNCERTAIN','FAIL_RETRY'].includes(result.verdict))
 await wait(b,650);await out(b.locator('body'),250)
 await picture(b,'inspect',[320,390])

}
