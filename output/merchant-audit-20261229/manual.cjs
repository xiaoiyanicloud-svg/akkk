module.exports=async tools=>{
 const {d,who,say,store,txt,wait,el,click,seen,net,save,page,shot,desk,login,guides,put,inspect,assert}=tools
 const p=await page(who,600,false)
 await login(p);await click(p,'发布新产品');await seen(p,'选择文件')
 const fill=async()=>{
   await p.getByLabel('完整型号',{exact:true}).fill('CQ-07A')
   await p.getByLabel('产品名称',{exact:true}).fill('演练用净水机')
   await p.getByLabel('品牌',{exact:true}).fill('合成澄泉')
 }
 const one=async(word,title)=>{
   await click(p,'手动补一项')
   await p.locator('.lreading button').filter({hasText:word}).first().click()
   await p.getByLabel('所属栏目').selectOption('manual')
   await p.getByLabel(/标题 · 从原文中选取/).fill(title)
   await p.getByLabel(/标题 · 从原文中选取/).blur();await wait(p,300)
   const c=p.getByRole('checkbox',{name:/允许买家查看/});await c.click()
   if(!await c.isChecked())await c.press('Space')
   assert(await c.isChecked())
   await shot(p,'30-edit-manual',[600])
   await click(p,'存回初稿')
   await seen(p,'保存为产品私稿')
   const pending=net(p,'/guide-intake/adopt');await click(p,'保存为产品私稿')
   const r=await pending,a=await r.json()
   say('manual-adopt',{name:word,status:r.status(),err:a.detail,targets:a.targets?.map(t=>t.title)})
   await wait(p,450);return a
 }
 await put(p,['随箱使用说明.txt']);await inspect(p,false)
 await fill();const first=await one('标有滤芯字样','提示图标')
 if(!first.product_id){
   await shot(p,'31-manual-block',desk)
   await click(p,'调整资料')
   await click(p,'移除')
   await p.locator('textarea').fill('品牌：合成澄泉\n产品名称：演练用净水机\n型号：CQ-07A\n请看面板上标有滤芯字样的区域，观察这里的提示图标。')
   const ack=net(p,'/sources')
   await click(p,'加入本次资料');await ack;await seen(p,'粘贴资料.txt')
   await inspect(p,false);if(await p.getByLabel('完整型号',{exact:true}).count())await fill();else say('manual-identity-after-replace','保留且隐藏之前所填的机型、品牌与名称')
   const a=await one('标有滤芯字样','提示图标');assert(a.product_id);store('manual-draft',a)
 }
 await require('./publish.cjs')({...tools,current:p,prefix:'32'})
}
