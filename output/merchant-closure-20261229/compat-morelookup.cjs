module.exports=async({A,B,H,d,page,txt,el,click,net,login,wait,seen,picture,assert,mixed=false})=>{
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
 await click(p,'辅导整理')
 await click(p,'打开收件箱')
 const source=await netUpload()
 async function netUpload(){
  const text='机型|面板|盒标\nCQ-07A|横条|AU-7\nCQ-07B|圆环|BU-8\nCQ-07A|横条|AU-7|技术|合成张工|确认适配\nCQ-07A|横条|AU-7|售后|合成刘工|专业人员更换'
  for(const file of [{name:'合成横条.txt',mimeType:'text/plain',buffer:Buffer.from(text)},require('path').join(__dirname,'lab','files','面板二.png')]){
   const [r]=await Promise.all([net(p,'/sources'),box.locator('input[type=file]').first().setInputFiles(file)])
   assert.equal(r.status(),200)
   const name=(await r.json()).receipt.original_name
   const card=box.locator('article.source-card').filter({hasText:name}).first()
   await card.getByText('归属与权限').click()
   await card.getByLabel('产品说明书',{exact:true}).check()
   if(name.endsWith('.png')){
     await card.getByLabel('允许生成展示副本').check()
     await card.getByLabel('允许厂家核准后展示选中的图片').check()
   }
   const r2=await doIt('保存归属与权限','/bindings')
   assert(r2.binding.product_id);assert.equal(r2.binding.ai_allowed,false)
   await wait(p,410)
  }
 }
 const reload=net(p,'/lookups','GET')
 await p.getByRole('button',{name:'关闭收件箱'}).click()
 const result=await(await reload).json()
 console.log('当前对象',Object.keys(result))
 await click(p,'核对原表')
 const photo=p.getByLabel('面板实拍图',{exact:true})
 if(!await photo.isVisible())await click(p,'看实物')
 await photo.selectOption({index:1})
 const line=p.locator('button.register').filter({hasText:'AU-7'})
 assert.equal(await p.locator('button.register').filter({hasText:'BU-8'}).count(),0)
 await line.first().click()
 await picture(p,'table',[600,900])
 const draft=await doIt('保存横条款私稿','/lookups')
 assert.equal(draft.marking,'AU-7');assert.equal(draft.line,2)
 const tech=el(p,'登记横条款技术确认')
 await tech.waitFor()
 assert(await tech.isDisabled())
 const confirm=()=>p.getByLabel(/我已核对答复人/).check()
 await confirm()
 const r=await doIt(tech,'/review')
 assert(r.tech&&!r.service)
 await wait(p,540)
 const ss=el(p,'登记售后确认')
 if(!await ss.isVisible())await click(p,'核对售后回执')
 await confirm()
 assert(await ss.isDisabled())
 await p.getByLabel(/允许交接摘要/).check()
 await picture(p,'bill',[600,900])
 const full=await doIt(ss,'/review')
 assert(full.tech&&full.service)
 await click(p,'确认本次发布范围')
 await click(p,'仅适配查询')
 await picture(p,mixed?'pickscope':'mixblocked',[600,900])
 if(!mixed){
  await seen(p,'暂不能合并试走')
  assert(!await el(p,'冻结内容并试走').isVisible())
  assert(!await el(p,'继续上次冻结的试走').isVisible())
  await click(p,'回到本款回执')
  await seen(p,'确认本次发布范围')
  console.log('默认门禁在冻结和范围写入之前拦截，两个答复仍可回看')
  return
 }
 const freeze=net(p,'/candidates')
 const scoped=await doIt('冻结内容并试走','/scope')
 assert(scoped.tech&&scoped.deferred_service&&!scoped.service)
 const cand=await freeze
 console.log('冻结适配查询',cand.status())
 const data=await cand.json()
 assert.equal(cand.status(),200,JSON.stringify(data.detail))
 console.log('冻结范围',Object.keys(data.snapshot))
 p.setDefaultTimeout(12500)
 await seen(p,'查看并授权发布')
 const pending=()=>p.locator('button.listrow').filter({hasText:'去试走'}).first()
 const count=await p.locator('button.listrow').filter({hasText:'去试走'}).count()
 console.log('试走总数',count)
 assert.equal(count,14)
 assert(await el(p,'查看并授权发布').isDisabled())
 await picture(p,'mixedlist',[600,900])
 for(let i=0;i<count;i++){
  const row=pending()
  const name=await row.innerText()
  console.log('试走',i+1,name.split('\n')[0])
  const [start]=await Promise.all([net(p,'/trial-sessions'),row.click()])
  assert.equal(start.status(),200)
  if(name.includes('查型号')){
    await click(p,'横条')
    await seen(p,'面板选错了，重新选')
    assert((await txt(p)).includes('AU-7'))
    assert(!(await txt(p)).includes('BU-8'))
  }else if(name.includes('面板无法辨认')){
    await click(p,'都不像，或看不清')
  }else if(name.includes('未知款式辨识回退')){
    await seen(p,'都不像 / 已丢失 / 不确定（直接联系人工）')
    const pane=p.locator('.runner-shell')
    await seen(p,'未单独标明款式')
    assert.doesNotMatch(await pane.innerText(),/default|STANDARD_DIRECT/)
    assert(!/AU-7|BU-8/.test(await pane.innerText()))
    await picture(p,'mixscope',[600,900])
    const ack=el(p,'确认通过辨识回退试走')
    assert(await ack.isDisabled())
    await pane.getByRole('checkbox').first().check()
    await ack.click()
    await p.getByText('已通过 '+(i+1)+' / '+count,{exact:true}).waitFor()
    continue
  }else if(name.includes('已查仍亮')){
    await click(p,'换过了，提示还亮')
    await click(p,'查过了，还是亮')
  }else{
   await seen(p,'重新试走');await wait(p,220)
   const body=await txt(p),handoff=body.includes('检查能否顺利交给店铺')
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
       const ok=p.locator('.results button').filter({hasText:/符合预期|已看完/})
       if(await ok.count()){await ok.first().click();break}
       await p.locator('.target-view .ling-main').first().click()
       await wait(p,300)
     }
   }
  }
  await seen(p,'确认此项通过')
  await click(p,'确认此项通过')
  await p.getByText('已通过 '+(i+1)+' / '+count,{exact:true}).waitFor()
 }
 await click(p,'查看并授权发布')
 await p.getByLabel('厂家授权人').fill('本地合成验收')
 await p.getByLabel(/我已核对适用范围/).check()
 const receipt=await doIt('授权发布','/publications')
 console.log('签发完成',Object.keys(receipt))
 await wait(p,520)
 await picture(p,'mixedreceipt',[600,900])
 const w=await netWorkspace()
 async function netWorkspace(){
    const [resp]=await Promise.all([net(p,'/workspace','GET'),desk()])
    return (await resp.json()).products.find(x=>x.model_code==='CQ-07A')
 }
 const fresh=await page('mixedbuyer',390)
 const read=net(fresh,'/published','GET')
 const code=w.channels[0]?.short_code
 assert(code)
 await fresh.goto(H+'/s/'+code)
 const data2=await(await read).json()
 console.log('买家回读',data2.release_no,data2.event_id===receipt.publication.event_id,data2.directory?.targets?.length,Object.keys(data2.lookup||{}))
 assert.equal(data2.release_no,2)
 assert.equal(data2.event_id,receipt.publication.event_id)
 await wait(fresh,630);await out(fresh.locator('body'),390);await hints(fresh)
 assert.equal(data2.directory.targets.length,3)
 assert.doesNotMatch(await txt(fresh),/default|STANDARD_DIRECT/)
 await picture(fresh,'mixedbuyer',[320,390])
 await click(fresh,'查滤芯型号');await click(fresh,'横条')
 await seen(fresh,'面板选错了，重新选')
 assert.match(await txt(fresh),/AU-7/)
 assert.doesNotMatch(await txt(fresh),/BU-8|专业人员更换|default|STANDARD_DIRECT/)
 await picture(fresh,'mixedanswer',[320,390])
 console.log('原码第2版保留3项指南，横条查到AU-7，无BU-8及未发布的售后承诺')
}
