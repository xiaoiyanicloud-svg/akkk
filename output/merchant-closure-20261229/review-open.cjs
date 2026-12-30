// 演练前使用合成运营身份开一家新店。参与者只能取得该店负责人的临时浏览器会话。
module.exports=async ({B,who,page,ops,onboard,login,net,assert,seen,save})=>{
  const o=await page('ops',900,false)
  await ops(o)
  await onboard(o,who)
  await o.context().close()
  const p=await page(who,900,false)
  const workspace=net(p,'/merchant/workspace','GET')
  await login(p,who)
  const initial=await (await workspace).json()
  assert.deepEqual(initial.products,[])
  assert.equal(initial.guide_release_enabled,false)
  await p.goto(B+'/guides')
  await seen(p,'发布新产品')
  await save(p)
}
