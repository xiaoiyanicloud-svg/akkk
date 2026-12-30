// 初始业务约束验证。后续用 moreentry 单独复核。
module.exports=async({A,B,H,d,page,assert,click,net,seen,wait,txt,el,picture,login})=>{
 const v=A+'/api/v1/merchant'
 for(const role of ['revise','manual','labcase']){
  const p=await page('owner',900)
  await p.goto(B+'/login')
  await p.getByPlaceholder('请输入账号').fill(d.prefix+role)
  await p.getByPlaceholder('请输入密码').fill(d.seller)
  const req=net(p,'/merchant/login');await click(p,'登录工作台')
  const headers={Authorization:'Bearer '+(await (await req).json()).access_token}
  const r=await p.request.get(v+'/workspace',{headers})
  assert.equal(r.status(),200)
  const products=(await r.json()).products
  const id=role==='labcase'?'draftwater':products[0].id
  const list=async()=> (await (await p.request.get(v+'/entries?product_id='+id,{headers})).json()).items
  const first=await list()
  const main=first.filter(e=>e.kind==='primary')
  assert.equal(main.length,1)
  const path=v+'/products/'+id+'/entries',token_key='cs-route-'+role
  const add=async(data)=>p.request.post(path,{headers,data})
  if(role==='revise'){
    const second=await add({token_key:'second-main',kind:'primary'})
    console.log('新增主入口',second.status(),'本款主入口数',(await list()).filter(e=>e.kind==='primary').length)
  }
  const channel=await add({token_key,kind:'channel_entry',channel_limit:'STANDARD_DIRECT'})
  assert.equal(channel.status(),200)
  console.log(role,'新增客服渠道状态',(await channel.json()).status)
  if(role==='labcase'){
    await require('./compat-legacy.cjs')({A,B,H,d,page,assert,click,net,seen,wait,txt,el,picture:async()=>{},login})
    const all=await list()
    console.log('存量模板签发后，主入口与客服入口状态',all.find(x=>x.kind==='primary').status,all.find(x=>x.token_key===token_key).status)
  }
 }
}
