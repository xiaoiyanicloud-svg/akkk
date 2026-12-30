const assert=require('node:assert/strict')

// business/sticker 已在 T8 的 60×40 版式完成首轮浏览器扫码登记。
module.exports=async({browser,page,tap,sc,shot,wait,api,H,views,openOps})=>{
 const ops=await page(browser,900)
 const model=views.T8
 const merchant=await page(browser,900,'owner')
 // 上一页“产品指南”也有“选择机型”。等待贴纸页自己的工作区和批次选择器。
 const [workspace]=await Promise.all([
  merchant.waitForResponse('**/api/v1/merchant/workspace'),
  merchant.getByText(/贴纸部署/).first().click(),
 ])
 assert.equal(workspace.status(),200)
 const sticker=merchant.locator('section').filter({has:merchant.locator('select[aria-label="硬件批次"]')}).last()
 const product=sticker.getByLabel('选择机型')
 await product.selectOption(model.pid)
 assert.equal(await product.inputValue(),model.pid)
 await sticker.getByText(/60×40mm 外箱/).first().click()
 const pull=async()=>{
  assert.equal(await product.inputValue(),model.pid)
  const [response]=await Promise.all([
   merchant.waitForResponse(r=>r.url().endsWith('/'+model.pid+'/stickers/status')&&r.request().postDataJSON().size==='60x40'),
   tap(merchant,'刷新记录'),
  ])
  assert.equal(response.status(),200)
 }
 await pull()
 const button=merchant.getByRole('button',{name:/下载批量印刷包/})
 await openOps(ops)
 await ops.goto(api+'/internal/#inspection/'+encodeURIComponent(model.pid))
 await ops.locator('.inspect').waitFor()
 const choose=async()=>{
  const s=ops.getByLabel('入口与批次')
  if(await s.count()){
    const choice=await s.locator('option').evaluateAll((items,v)=>items.find(x=>x.textContent.includes(v))?.value,model.entry)
    assert(choice!==undefined,'expected a current entry')
    await s.selectOption(choice)
  }
 }
 await choose()
 const refresh=async()=>{
  const done=ops.waitForResponse(r=>r.url().includes('/inspection/'+model.pid)&&r.request().method()==='GET')
  await tap(ops,'刷新巡检')
  assert.equal((await done).status(),200)
  await wait(ops,250)
 }
 const post=async caption=>{
  const saved=ops.waitForResponse(r=>r.url().includes('/inspection/'+model.pid)&&r.request().method()==='POST')
  await tap(ops,caption)
  assert.equal((await saved).status(),200)
 }
 if(!await sc(ops,'待商家重验').isVisible()){
  if(await sc(ops,'本次复核通过').isVisible()) await tap(ops,'仍不一致，要求重验')
  else await tap(ops,'退回商家核对样贴')
  await ops.getByLabel('退回原因').selectOption('layout')
  await post('确认退回并锁定批印')
 }
 await sc(ops,'待商家重验').waitFor()
 assert.equal(await sc(ops,'本次复核通过').count(),0)
 await shot(ops,'inspection-hold',[600,900])
 await pull()
 await merchant.getByText(/平台退回核对/).waitFor()
 assert(await button.isDisabled())
 await shot(merchant,'inspection-owner',[600,900])
 const begin=merchant.waitForResponse('**/stickers/sample-check')
 await merchant.getByRole('button',{name:/^(开始验样|重新验样)$/}).click()
 const started=await begin
 assert.equal(started.status(),200)
 const design=started.request().postDataJSON()
 assert.equal(design.publication_id,model.event)
 await merchant.getByLabel(/10 分钟内扫本批样贴/).waitFor()
 const phone=await page(browser,390)
 await phone.goto(H+'/g/'+design.entry_code+'?batch='+encodeURIComponent(design.batch_code))
 const code=await phone.locator('aside strong').first().innerText()
 assert.match(code,/^[A-F0-9]{10}$/)
 await merchant.getByLabel(/10 分钟内扫本批样贴/).fill(code)
 await merchant.getByRole('checkbox',{name:/已用手机实扫/}).check()
 const submitted=merchant.waitForResponse('**/stickers/sample-check')
 await tap(merchant,'记录通过')
 assert.equal((await submitted).status(),200)
 await sc(merchant,'商家已登记重验，等平台复核').waitFor()
 assert(await button.isDisabled())
 await refresh()
 await sc(ops,'本次复核通过').waitFor()
 await shot(ops,'inspection',[600,900,1440])
 await tap(ops,'本次复核通过')
 await post('确认结束复核')
 await sc(ops,'本次样贴已复核').waitFor()
 await pull()
 await sc(merchant,'平台已复核本次样贴').waitFor()
 const dl=merchant.waitForResponse('**/stickers/bulk')
 await button.click()
 assert.equal((await dl).status(),200)
 await shot(ops,'inspection-done',[900])
 console.log('PASS 64 T8 manufacturer recheck -> locked until platform confirmation -> bulk 200, unchanged publication')
}
