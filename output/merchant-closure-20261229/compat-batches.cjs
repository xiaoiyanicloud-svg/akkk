// 双批次合成件通过真实商家接口创建，不直写数据库。再用买家浏览器操作。
module.exports=async({A,B,H,d,page,txt,click,net,wait,seen,picture,assert})=>{
 const m=await page('legacy-fixture',900)
 await m.goto(B+'/login')
 await m.getByPlaceholder('请输入账号').fill(d.prefix+'labcase')
 await m.getByPlaceholder('请输入密码').fill(d.seller)
 const login=net(m,'/merchant/login')
 await click(m,'登录工作台')
 const headers={Authorization:'Bearer '+(await (await login).json()).access_token}
 const call=async(method,tail,data,code=200)=>{
   const res=await m.request.fetch(A+'/api/v1/merchant/'+tail,{headers,method,data})
   assert.equal(res.status(),code,method+' '+tail+' '+res.status())
   return res.json()
 }
 const product_id='multicase'
 const created=await call('POST','products',{model_code:'MC-08',short_code:product_id,name_i18n:{zh:'合成分款样本'},brand_name_i18n:{zh:'演练'}})
 const step=(i,spec,word)=>({step_id:'step-'+spec+i,apply_specs:[spec],title:{zh:word+'核对第'+i+'处'},
    instruction:{zh:'请核对'+word+'第'+i+'处的图形。'},poster_url:'',scene:'unboxing_install'})
 const data=(tag,name,rev=1)=>({product_id,batch_code:tag,batch_label_i18n:{zh:name},
   content:{supported_langs:['zh'],spec_options:[{key:'A',label:{zh:'圆形标志'}},{key:'B',label:{zh:'三角标志'}}],
    unboxing_items:[{id:'shared',name:{zh:name+'卡片'},thumb_url:''}],
    steps:[step(1,'A',name+'圆形'),step(1,'B',name+'三角第'+rev+'版'),step(2,'B',name+'三角第'+rev+'版')],
    fault_cards:[{fault_id:'card',error_code:'T01',led_anim_type:'none',symptom_title:{zh:'看不清标志'},symptom_desc:{zh:'标志位置可能被遮挡。'},prechecks:[{q:{zh:'能看清标志位置吗'}}]}]}})
 const cover=async(gid,body)=>{
   const shelf=await call('GET','workspace')
   const guide=shelf.products.find(p=>p.id===product_id).guides.find(g=>g.id===gid)
   const draft=await call('PUT','guides/'+gid,{...body,expected_review:guide.review_digest})
   await call('POST','guides/'+gid+'/authorize',{product_id,expected_review:draft.review_digest,agreed:true,confirmed_by:'本机演练核对人'})
 }
 await cover(created.guide_id,data('A1','蓝盒'))
 const second=await call('POST','guides',data('B1','白盒'))
 await cover(second.guide_id,data('B1','白盒'))
 const b=await page('multicase',390),base=H+'/s/'+product_id
 const goto=async tail=>{
   const loaded=net(b,'/api/h5/models/'+product_id,'GET')
   await b.goto(base+tail)
   assert.equal((await loaded).status(),200)
   await wait(b,300)
 }
 const inText=async re=>{await b.getByText(re).first().waitFor()}
 const tap=async re=>{await b.getByText(re).first().click()}
 await goto('/unboxing?batch=missing&lang=zh')
 await seen(b,'请核对产品批次')
 assert.doesNotMatch(await txt(b),/卡片|圆形标志/)
 await picture(b,'choose',[320,390,430])
 await click(b,'A1')
 await seen(b,'请先核对上方规格')
 assert(await b.getByRole('button',{name:'请先核对上方规格'}).isDisabled())
 await click(b,'三角标志')
 await click(b,'蓝盒卡片')
 assert.match(await txt(b),/1\s*\/\s*1/)
 await click(b,'圆形标志')
 assert.match(await txt(b),/0\s*\/\s*1/)
 await click(b,'蓝盒卡片')
 await goto('/unboxing?batch=B1&lang=zh')
 assert.match(await txt(b),/白盒卡片/)
 assert.match(await txt(b),/0\s*\/\s*1/)
 assert.doesNotMatch(await txt(b),/蓝盒卡片/)
 await click(b,'三角标志')
 await click(b,'查看安装步骤')
 await inText(/白盒三角第1版核对第1处/)
 assert.equal(new URL(b.url()).searchParams.get('batch'),'B1')
 assert.equal(new URL(b.url()).searchParams.get('lang'),'zh')
 assert.doesNotMatch(await txt(b),/白盒圆形核对|蓝盒/)
 console.log('PASS 未知批次要求重选，未选规格不进步骤，切规格清勾选，切批次不混用相同物品 ID')
 await click(b,'目录')
 await tap(/白盒三角第1版核对第2处/)
 await click(b,'完成安装')
 await inText(/白盒三角第1版核对第1处/)
 assert.doesNotMatch(await txt(b),/已看到最后一步|已确认本次操作完成/)
 await wait(b,2300)
 await click(b,'已装好，下一步')
 await click(b,'完成安装')
 const confirm='我已确认安装完成并检查无异常'
 await seen(b,confirm)
 await cover(second.guide_id,data('B1','白盒',2))
 const stale=net(b,'/api/h5/events')
 await click(b,confirm)
 assert.equal((await stale).status(),409)
 assert.doesNotMatch(await txt(b),/你已确认本次操作完成/)
 await goto('?batch=B1')
 assert.doesNotMatch(await txt(b),/继续第|第1版/)
 await click(b,'确认适用规格')
 await seen(b,'请先核对上方规格')
 await click(b,'三角标志')
 await click(b,'查看安装步骤')
 await inText(/白盒三角第2版核对第1处/)
 await picture(b,'revision',[320,390,430])
 console.log('PASS 点击目录跳到末步需回补首步，发布后旧窗 409，旧书签失效，新版从头核对')
 await goto('/faults?batch=B1&fault=card')
 const done=b.getByRole('button',{name:/已解决|确认.*解决/}).first()
 await done.waitFor()
 assert(await done.isDisabled())
 await tap(/能看清标志位置吗/)
 assert(await done.isEnabled())
 const solved=b.waitForResponse(r=>r.url().endsWith('/api/h5/events') && r.request().postDataJSON().event_type==='FAULT_SOLVED')
 await done.click()
 const event=await solved
 assert.equal(event.status(),201)
 const reply=await event.json()
 assert.equal(reply.fault_id,'card')
 assert.equal(reply.audience_key,'B')
 assert.equal(reply.task_ref.length,64)
 console.log('PASS 实际核对后故障恢复 201，绑定 B1 批次最新内容、规格 B 与原故障')
}
