// 使用旧接口放入两份合成存量件，点击下载、删除和迁入。准备动作不计入界面成功请求。
module.exports=async({A,B,page,d,assert,click,el,net,seen,picture,wait,txt})=>{
 const m=await page('legacy-setup',900)
 await m.goto(B+'/login')
 await m.getByPlaceholder('请输入账号').fill(d.prefix+'labcase')
 await m.getByPlaceholder('请输入密码').fill(d.seller)
 const request=net(m,'/merchant/login')
 await click(m,'登录工作台')
 const headers={Authorization:'Bearer '+(await (await request).json()).access_token}
 const base=A+'/api/v1/merchant'
 const work=await m.request.get(base+'/workspace',{headers})
 assert.equal(work.status(),200)
 const prod=(await work.json()).products.find(p=>p.id==='draftwater')
 const root='/products/'+prod.id+'/guides/'+prod.guides[0].id+'/materials/manual'
 const names=['旧批次依据.txt','待剔除附件.txt']
 const contents=names.map((_,i)=>Buffer.from('合成说明书 DRAFTWATER 版本 '+(i+1)+'\n核对底座标识。','utf8'))
 for(const [i,name] of names.entries()){
   const r=await m.request.post(base+root,{headers,multipart:{file:{name,mimeType:'text/plain',buffer:contents[i]}}})
   assert(r.ok(),'准备旧资料 '+r.status())
 }
 console.log('旧接口准备两件，仅写合成库副本')
 const open=async()=>{
   await m.goto(B+'/guides?product=draftwater')
   await m.getByText('产品说明书',{exact:true}).filter({visible:true}).first().click()
   await click(m,'本栏资料')
   await seen(m,names[0])
 }
 await open()
 await picture(m,'oldfiles',[600,900])
 const download=async()=>{
    const [file]=await Promise.all([m.waitForEvent('download'),m.getByLabel('下载 '+names[0],{exact:true}).click()])
    assert.deepEqual(require('node:fs').readFileSync(await file.path()),contents[0])
 }
 await download()
 await m.getByLabel('删除 '+names[1],{exact:true}).click()
 await click(m,'取消');await seen(m,names[1])
 await m.getByLabel('删除 '+names[1],{exact:true}).click()
 const [removed]=await Promise.all([m.waitForResponse(r=>r.url().includes(root+'/')&&r.request().method()==='DELETE'),click(m,'确认删除')])
 assert(removed.ok())
 await el(m,names[1]).waitFor({state:'hidden'})
 const [imported]=await Promise.all([net(m,'/import'),click(m,'收入收件箱')])
 const item=(await imported.json()).receipt
 assert.equal(item.origin,'migration')
 assert.deepEqual(item.bindings[0].rights,['internal_read'])
 assert.equal(item.bindings[0].ai_allowed,false)
 await open()
 await download()
 assert.equal(await el(m,names[1]).count(),0)
 assert.equal(await el(m,names[0]).count(),1)
 assert.equal(await el(m,'收入收件箱').count(),0)
 assert.match(await txt(m),/标准收件箱/)
 await picture(m,'newfiles',[600,900])
 console.log('PASS 删除先取消后确认，迁入前后下载字节一致，刷新仅留一项，未授权 AI 或对外展示')
}
