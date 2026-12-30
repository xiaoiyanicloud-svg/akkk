module.exports=async({A,B,H,d,who,file,store,load,say,txt,wait,el,click,seen,net,save,page,shot,desk,login,guides,put,inspect,assert})=>{
 const p=await page(who,600,false)
 await login(p);await click(p,'发布新产品');await seen(p,'选择文件')
 const clean=async()=>{
  if(await el(p,'调整资料').isVisible())await click(p,'调整资料')
  if(await el(p,'清除续办位置').isVisible()){
    await click(p,'清除续办位置');await wait(p,400)
    await click(p,'发布新产品');await seen(p,'选择文件')
  }else{await guides(p);await click(p,'发布新产品');await seen(p,'选择文件')}
 }
 const textFile=(name,words)=>({name,mimeType:'text/plain',buffer:Buffer.from(words)})
 const upload='**/api/v1/merchant/sources'
 await p.route(upload,async route=>{
   if(route.request().method()!=='POST')return route.continue()
   const stored=await route.fetch();say('lost-ack',stored.status());await route.abort('failed')
 },{times:1})
 await put(p,['随箱说明.pdf'])
 await seen(p,'仅重试这份');await shot(p,'20-retry',[600]);say('retry-message',await p.locator('.warn').first().innerText())
 const req=net(p,'/sources');await click(p,'仅重试这份')
 const r=await req,result=await r.json();say('retry-replay',{status:r.status(),keys:Object.keys(result),replayed:result.idempotent_replay})
 await seen(p,'随箱说明.pdf')
 await put(p,['无文字层.pdf','图文混排.pdf','可编辑说明书.docx','随箱使用说明.txt'])
 await inspect(p);await shot(p,'21-normal',desk);await click(p,'核对整理结果')
 await shot(p,'22-read',[600,900]);await click(p,'返回上一步');await clean()
 await put(p,['多页手册.pdf','标注资料.txt']);await inspect(p)
 say('pages-error',(await txt(p)).slice(0,245));await shot(p,'23-pages',[600]);await clean()
 await put(p,Array.from({length:17},(_,i)=>textFile('分件'+(i+1)+'.txt','型号：CQ-07A\n产品说明书｜标识'+(i+1)+'｜封面印有标识。')))
 say('17-selected',await p.locator('.lcell').count());await inspect(p)
 say('count-error',(await txt(p)).slice(0,330));await shot(p,'24-17-files',[600]);await clean()
 await put(p,['标注资料.txt','机型补充.txt','补充依据.txt'])
 const a=await inspect(p);assert.equal(a.models.length,2);await shot(p,'25-multi',desk)
 const choice=net(p,'/guide-intake/inspect');await p.getByRole('button',{name:/只做 CQ-07A/}).click()
 const b=await (await choice).json()
 say('choice',{selected:b.selected,other:b.targets.some(t=>t.summary.includes('BU-8')),conflicts:b.conflicts.length})
 await seen(p,'暂缓这一项');await shot(p,'26-conflict',desk)
 await click(p,'暂缓这一项');say('defer',await p.locator('fieldset').count())
 await clean()
 await p.locator('textarea').fill('品牌：合成澄泉\n产品名称：合成测试机\n型号：ZS-77\n使用教程｜查找提示｜找到面板图标。｜看清提示。')
 await click(p,'加入本次资料');await seen(p,'粘贴资料.txt')
 await inspect(p)
 await click(p,'配图与细节')
 await p.getByRole('checkbox',{name:'允许制作展示副本用于买家指南'}).check()
 await p.locator('form input[type=file]').first().setInputFiles(file('面板.png'))
 await wait(p,1200);await shot(p,'27-inline',desk)
 say('inline-after-upload',(await txt(p)).slice(-620))
 if(await el(p,'存回初稿').isVisible()){await click(p,'存回初稿');await wait(p,500);say('inline-save',(await txt(p)).slice(-650));await shot(p,'28-inline-save',[600])}
}
