module.exports=async tools=>{
 const {B,d,who,file,store,load,say,txt,wait,el,click,seen,net,save,page,shot,desk,login,guides,put,inspect,assert}=tools
 const p=await page(who,600,false)
 const simple=who==='natural',prefix=simple?'35':'36'
 await login(p);await click(p,'发布新产品');await seen(p,'选择文件')
 await put(p,simple?['自然随箱说明.docx']:['四项原文.txt','整机.png'])
 if(!simple){
   await p.getByRole('checkbox',{name:/允许制作图片副本/}).click()
   await p.getByText(/有展示许可/).first().waitFor()
 }
 const original=await inspect(p)
 assert.equal(original.selected,'CQ-07A')
 assert.equal(original.targets.length,simple?2:4)
 if(simple){
   assert.deepEqual(original.targets.map(t=>t.kind),['reference','reference'])
   assert(original.pending_codes.some(t=>t.codes.includes('AU-7')))
   await p.getByLabel('品牌',{exact:true}).fill('合成澄泉')
   await p.getByLabel('产品名称',{exact:true}).fill('演练用净水机')
   await click(p,'本轮暂缓');assert.equal(await p.locator('fieldset').count(),1)
   await p.locator('button').filter({hasText:'恢复本项'}).click()
   assert.equal(await p.locator('fieldset').count(),2)
   await click(p,'核对整理结果')
   await shot(p,prefix+'-paragraphs',[600,900]);await click(p,'返回上一步')
 }else await p.getByLabel('整机图').selectOption({index:1})
 await click(p,'全部设为买家查看 + 小灵引用')
 await shot(p,prefix+'-source',desk)
 const saved=net(p,'/guide-intake/adopt')
 await click(p,'保存为产品私稿')
 const a=await (await saved).json()
 assert(a.product_id,a.detail)
 store(who+'-draft',a)
 say('adopt',{source:simple?'Word 原件':'四栏资料',targets:a.targets.length,version:a.revision,canTrial:a.can_trial})
 await save(p)
 await require('./publish.cjs')({...tools,current:p,prefix,dropReceipt:simple})
 const result=load(who+'-public1')
 assert.equal(result.directory.targets.length,simple?2:4)
 if(simple){
   assert(!JSON.stringify(result).includes('AU-7'))
   assert(result.directory.targets.every(t=>t.source.includes('正文第')&&!t.steps[0].expected_result))
 }
 say('release-source',{event:result.event_id,items:result.directory.targets.map(t=>[t.title,t.source])})
}
