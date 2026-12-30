module.exports=async ({A,B,d,who,txt,net,say,page,wait,shot,desk,el,click,seen,login,assert})=>{
 assert.equal(who,'labcase')
 const p=await page(who,1440,false)
 const log=net(p,'/merchant/login')
 await login(p)
 const headers={Authorization:'Bearer '+(await (await log).json()).access_token}
 const V=A+'/api/v1/merchant/'
 const get=async()=>{const w=await p.request.get(V+'workspace',{headers});return w.json()}
 for (const [id,name] of [['draftprint','合成 3D 打印机'],['draftwater','合成演练机']]){
   if((await get()).products.some(r=>r.id===id))continue
   const r=await p.request.post(V+'products',{headers,data:{short_code:id,model_code:id.toUpperCase(),name_i18n:{zh:name},brand_name_i18n:{zh:'合成'},template_type:'water_v1'}})
   assert.equal(r.status(),200)
 }
 async function open(id){
   const q=await page(who,1440)
   await q.goto(B+'/guides?product='+id+'&section=settings')
   await q.getByRole('button',{name:'机型工具'}).waitFor()
   await seen(q,'添加服务说明')
   return q
 }
 const bad=await open('draftprint')
 await click(bad,'发布上线')
 await bad.getByText(/水饮模板不适用于打印设备/).waitFor()
 await shot(bad,'80-printer',[1440,600])
 const q=await open('draftwater')
 const t=await txt(q)
 assert(!/小件损坏免费直补|免费补寄/.test(t))
 await click(q,'发布上线');await q.getByText(/空稿不能授权/).waitFor()
 await shot(q,'80-empty',desk)
 say('M12-blank',{wrongTemplate:true,blank:true,freeByDefault:false})
 await q.getByRole('button',{name:'机型工具'}).click()
 await click(q,'AI 智能导入说明书')
 const raw='型号：DRAFTWATER\n安装指南｜核对底座｜查看底座的标记。｜能看清标记。'
 const control=q.getByPlaceholder(/请粘贴本款完整原文/)
 await control.fill(raw)
 const req=net(q,'/ai/parse-manual')
 await click(q,'AI 一键解析生成')
 const parsed=await (await req).json()
 assert.equal(parsed.content?.steps?.length,1,parsed.detail)
 assert.equal(parsed.spares.length+parsed.service_commitments.length,0)
 await seen(q,'返回修改输入')
 const merge=q.getByRole('button',{name:/合并补充/})
 assert(await merge.isDisabled())
 await shot(q,'80-select',desk)
 await q.getByText('全选',{exact:true}).first().click()
 assert(await merge.isEnabled());await merge.click()
 await wait(q,600)
 const writePaths=[]
 q.on('request',r=>{if(r.method()==='PUT')writePaths.push(new URL(r.url()).pathname)})
 const id=(await get()).products.find(a=>a.id==='draftwater').guides[0].id
 const posted=net(q,'/guides/'+id,'PUT')
 await q.getByTitle('保存草稿 (Ctrl+S)').click()
 const ack=await posted
 assert.equal(ack.status(),200)
 const input=ack.request().postDataJSON()
 assert.equal(input.expected_review.length,64)
 assert.deepEqual(input.commercials.spares,[])
 assert.equal(input.commercials.safety_notice_preset,'general')
 assert.equal(writePaths.length,1)
 await wait(q,1200)
 const cfg=(await get()).products.find(a=>a.id==='draftwater')
 assert.equal(cfg.service_commitments.length,0)
 assert.equal(cfg.guides[0].content.steps.length,1)
 assert.equal(cfg.guides[0].content.steps[0].instruction.zh,'查看底座的标记。　核对结果：能看清标记。')
 assert(!cfg.guides[0].content.steps[0].poster_url)
 await shot(q,'80-saved',desk)
 assert.equal((await p.request.get(A+'/api/h5/models/draftwater')).status(),403)
 say('legacy-import',{chosen:1,automatic:0,commercial:0,photos:0,status:403})
}
