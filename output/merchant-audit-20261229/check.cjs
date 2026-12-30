module.exports=async({who,load,say,txt,wait,click,page,shot,mobile,assert,seen})=>{
 const {href}=load(who+'-published')
 for(const find of [false,true]){
   const p=await page('check',320,false)
   await p.goto(href);await p.locator('.chapter').first().waitFor();await click(p,'安装教程')
   await p.locator('.ling-list .ling-row').filter({hasText:'开箱清单'}).first().click()
   const rows=p.locator('.check-line .ling-row')
   const status=async()=>await rows.evaluateAll(ns=>ns.map(n=>[n.innerText,n.getAttribute('aria-pressed'),n.disabled]))
   await rows.first().waitFor();await wait(p,400)
   if(find){
     await p.locator('.check-line .ling-link').first().click()
     await click(p,'找到了，回到清单');await rows.first().waitFor();await wait(p,400)
   }
   say('unbox-before',{find,rows:await status()})
   for(let i=0;i<3;i++){
     const row=rows.nth(i)
     if(await row.getAttribute('aria-pressed')!=='true')await row.click()
     await wait(p,180);say('unbox-toggle',{find,i,rows:await status()})
   }
   await shot(p,'check-list'+find,mobile)
   const next=p.locator('.target-view .ling-main').first()
   assert(await next.isEnabled());await next.click();await wait(p,500)
   say('unbox-result',{find,text:await txt(p)})
   await shot(p,'check-result'+find,[390]);await p.close()
 }
}
