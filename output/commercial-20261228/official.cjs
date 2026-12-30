const assert=require('node:assert/strict'),path=require('node:path')
module.exports=async({browser,page,tap,sc,shot,wait,text,H})=>{
 if(process.argv[3]==='publish'){
  const ret=require('node:child_process').spawnSync(process.env.LAB_TEST_PY,['-u','../official_claim.py'],{encoding:'utf8',timeout:90000})
  console.log(ret.stdout,ret.stderr)
  assert.equal(ret.status,0)
 }
 const p=await page(browser,390)
 p.setDefaultTimeout(10000)
 const open=async()=>{
  await p.goto(H+'/g/ro600')
  await p.getByRole('navigation').getByText('补件',{exact:true}).first().click()
 }
 await open()
 const form=p.locator('.claim-review')
 const select=form.locator('select')
 const eligibility=p.waitForResponse(r=>r.url().includes('claim-eligibility?'))
 await select.selectOption({label:'蓝色卡扣'})
 const info=await (await eligibility).json()
 assert(info.publication_id && info.eligible)
 const send=form.getByText('提交给店铺')
 await form.locator('input[type=file]').setInputFiles(path.resolve(__dirname,'../platform-q-20261228-0149/lab/device.png'))
 assert(await send.isDisabled())
 await form.locator('input[type=checkbox]').check()
 await shot(p,'published-claim',[320,390,430])
 const sent=p.waitForResponse(r=>r.url().includes('/api/h5/claims?')&&r.request().method()==='POST')
 await send.click()
 const r=await sent
 assert.equal(r.status(),201)
 const ticket=await r.json()
 assert.equal(ticket.publication_id,info.publication_id)
 await form.getByText(new RegExp(ticket.code)).waitFor()
 await open()
 await form.getByText(new RegExp(ticket.code)).waitFor()
 await form.getByText('等待店铺处理',{exact:true}).waitFor()
 await shot(p,'published-receipt',[390])
 console.log('PASS S04 scoped part, 201 same event, receipt from original entry')
}
