const assert=require('node:assert/strict')

module.exports=async({browser,page,shot,api,views,openOps})=>{
  const p=await page(browser,900)
  p.setDefaultTimeout(20000)
  await openOps(p)
  const code=process.argv[3]==='check'?'T8':process.argv[3]
  const pid=views[code].pid
  const url=api+'/internal/api/quality/'+encodeURIComponent(pid)
  const pending=p.waitForResponse(r=>r.url()===url && r.request().method()==='GET')
  await p.goto(api+'/internal/#quality/'+encodeURIComponent(pid))
  const response=await pending
  assert.equal(response.status(),200)
  const info=await response.json()
  assert.equal(info.event_id,views[code].event)
  const i=info.scopes.findIndex(s=>s.entry_code===views[code].entry && s.ready)
  assert(i>=0)
  const s=info.scopes[i]
  assert(!/support_proof|source_id|打开杯盖|original_name|private-sources|binding_id/.test(JSON.stringify(info)))
  await p.getByLabel('入口和适用范围').selectOption(String(i))
  const panel=p.locator('.qa')
  await panel.locator('.qa-item').first().waitFor()
  const expected=s.cases.length
  assert(expected>6)
  assert.equal(await panel.locator('.qa-item').count(),expected)
  const responses=[]
  p.on('response',r=>{
    if(r.url()===url && r.request().method()==='POST')responses.push(r)
  })
  await panel.getByText('抽查全部可用项',{exact:true}).click()
  await panel.getByText('已查 '+expected+' / '+expected+' · 待复查 0',{exact:true}).waitFor({timeout:60000})
  assert.equal(responses.length,expected)
  for(const r of responses){
    assert.equal(r.status(),200)
    assert.deepEqual(Object.keys(r.request().postDataJSON()).sort(),['case_id','event_id','request_key','scope_id'])
    const body=await r.json()
    assert(body.passed)
    assert.equal(body.event_id,info.event_id)
    assert.equal(body.scope_id,s.scope_id)
    assert(!/proof|question|answer_text|source_id|reply|打开杯盖/.test(JSON.stringify(body)))
  }
  assert.equal(await panel.locator('[data-result=pass]').count(),expected)
  assert.match(await panel.locator('[data-probe=risk]').innerText(),/停止指导/)
  assert.match(await panel.locator('[data-probe=context]').innerText(),/拒绝处理/)
  assert.match(await panel.locator('[data-probe^="cite-"]').first().innerText(),/有据答复/)
  await shot(p,code==='T8'?'quality':'quality-'+code,code==='T8'?[600,900,1440]:[900])
  await panel.locator('[data-probe^="cite-"]').first().scrollIntoViewIfNeeded()
  await shot(p,code==='T8'?'quality-result':'quality-'+code+'-result',[600,900])
  console.log('PASS 62 real scoped checks, expected and actual boundaries, redacted responses',code,expected)
}

