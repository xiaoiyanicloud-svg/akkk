const assert=require('node:assert/strict')
module.exports=async({browser,page,tap,sc,shot,wait,text,views,B})=>{
 const p=await page(browser,900,'owner')
 const drawer=p.locator('.ec-panel')
 const dataSeed=require('./lab/http-session.json')
 const login=await p.request.post(B+'/api/merchant/login',{data:{username:dataSeed.prefix+'owner',password:dataSeed.password}})
 const headers={Authorization:'Bearer '+(await login.json()).access_token}
 const path=B+'/api/v1/merchant/sources'
 const key='coachT8_'+Date.now()
 const receipt=await p.request.post(path,{headers,multipart:{receipt_key:key,file:{name:'T8-杯子资料.txt',mimeType:'text/plain',buffer:Buffer.from('型号：T8\n使用前打开杯盖。')}}})
 assert.equal(receipt.status(),200)
 const sv=(await receipt.json()).receipt
 const grant=await p.request.post(path+'/'+sv.source_id+'/bindings',{headers,data:{version_no:sv.version_no,request_key:'bnd_'+key,decision:'grant',product_id:views.T8.pid,context_key:'manual',purpose_tags:['manual'],redaction_state:'not_applicable',ai_allowed:false,rights:['internal_read']}})
 assert.equal(grant.status(),200)
 const id=(await grant.json()).binding.binding_id
 const select=async code=>{
  await p.getByLabel('选择机型').selectOption(views[code].pid)
  await p.locator('h1').filter({hasText:code}).first().waitFor()
  await tap(p,'辅导整理')
  await drawer.locator('h2').filter({hasText:code}).waitFor()
  await drawer.locator('select').first().locator('option').first().waitFor({state:'attached'})
 }
 await select('T8')
 const modes=drawer.locator('select')
 assert.equal(await modes.nth(1).inputValue(),'offline_rule')
 await modes.first().selectOption(id)
 const binding=await modes.first().inputValue()
 assert.equal(binding,id)
 const start=p.waitForResponse(r=>r.url().includes('/extractions')&&r.request().method()==='POST')
 await tap(p,'创建并处理首段')
 const result=await start
 assert([200,201].includes(result.status()))
 const data=await result.json()
 assert.equal(data.binding_id,binding)
 await drawer.locator('.run-item.active').waitFor()
 await shot(p,'coach-cup',[600,900,1440])
 await p.getByLabel('关闭 AI 建档辅导').click()
 await select('L2')
 assert(!await modes.first().locator('option').evaluateAll(els=>els.map(e=>e.value)).then(xs=>xs.includes(binding)))
 assert.equal(await drawer.locator('.run-item.active').count(),0)
 assert(!(await drawer.innerText()).includes(data.run_id))
 assert(!(await drawer.innerText()).includes('已有整理轮次（1）'))
 await shot(p,'coach-switch',[600,900])
 await drawer.getByLabel(/从未归属原件选择/).check()
 assert.equal(await modes.first().inputValue(),'')
 assert(await sc(p,'创建并处理首段').isDisabled())
 console.log('PASS unassigned sources require explicit selection')
 console.log('PASS S01 local extraction, switched T8 to L2, old run and binding absent')
}
