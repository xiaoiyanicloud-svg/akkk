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
 await desk();await click(p,'编辑买家任务');await box.waitFor()
 const fill=(s,v)=>box.getByPlaceholder(s).fill(v)
 const start=async(k,t)=>{
   await box.getByLabel('新建对象类型').selectOption(k)
   await click(p,'新建')
   await fill('请输入真实名称',t)
 }
 const save=async t=>{
   const work=net(p,'/work','GET')
   await doIt(t,'/changes')
   await work
   await seen(p,'影响反查')
 }
 await start('step','查看包装角标')
 await fill('用一句清晰的动词句','对照包装盒左下角的合成标记。')
 await fill('如：听到','可以看清方框中的文字')
 await save('保存私有修订')
 await click(p,'资料依据 (0)')
 await fill('如：王工','模拟技术责任人')
 await fill('记录确认原话','仅在本次演练，外盒左下角有方框标记。')
 await save('添加依据并保存修订')
 await click(p,'职责核准')
 await fill('填写实际核对人','模拟技术责任人')
 const v=box.locator('input[type=checkbox]').first();await v.check()
 const updated=net(p,'/work','GET')
 await doIt('登记核准决定','/decisions')
 await updated
 await wait(p,150)
 await doIt('影响反查',/\/impact\?/,'GET')
 await picture(p,'impact',[600,900])
 await click(p,'返回列表')
 await start('service','核对不清时联系店铺')
 await fill('填写经过核实','无法确认时暂缓操作，通过订单会话联系购买店铺。')
 await save('保存私有修订')
 await click(p,'返回列表')
 await start('task','认清包装角标')
 await fill('说明完成该任务','确认能看清包装上的标记')
 for(const [i,name] of ['选择要关联的步骤','选择交接出口'].entries()){
   await box.getByLabel(name).selectOption({index:1})
   await box.getByRole('button',{name:'添加',exact:true}).nth(i).click()
 }
 await save('保存私有修订')
 await doIt('买家预览',/\/tasks\/.+\/preview$/,'GET')
 await wait(p,280);await out();await hints()
 await picture(p,'taskpreview',[600,900])
}
