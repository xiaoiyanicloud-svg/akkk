module.exports=async({B,d,who,login,save,say,txt,wait,click,seen,net,page,shot,assert})=>{
 const p=await page(who,600,false)
 p.setDefaultTimeout(20000)
 await login(p,who,d.seller,'/guides')
 await seen(p,'维护本款指南');await click(p,'发布新产品')
 await seen(p,'选择文件')
 if(!require('node:fs').existsSync(require('node:path').join(__dirname,'screens','40-more-600.png'))){
 let success=0
 p.on('response',r=>{if(r.url().endsWith('/sources')&&r.request().method()==='POST'&&r.ok())success++})
 await p.locator('.wizard input[type=file]').first().setInputFiles(Array.from({length:43},(_,i)=>({
   name:'分页收件'+(i+1)+'.txt',mimeType:'text/plain',buffer:Buffer.from('型号：RE-'+(101+i)+'\n产品说明书｜核对封面｜请对照所附说明卡。')
 })))
 await p.getByText(/27 件已收，未加入本轮/).first().waitFor({timeout:60000})
 await wait(p)
 assert.equal(success,43)
 say('paging',{received:success,selected:16,remainder:27})
 await shot(p,'40-more',[600,900])
 await click(p,'清除续办位置');await seen(p,'维护本款指南')
 await click(p,'发布新产品');await seen(p,'选择文件')
 }
 await p.getByRole('button',{name:/收件箱/}).first().click()
 const history=p.waitForResponse(r=>new URL(r.url()).searchParams.has('before')&&r.url().includes('/sources?'))
 await click(p,'加载更早的原件')
 const second=await history
 assert.equal(second.status(),200)
 const earlier=await second.json()
 assert(earlier.items.some(a=>a.original_name==='面板.png'))
 say('older',{returned:earlier.items.length,exists:true})
 await shot(p,'40-older',[600])
 await save(p)
}
