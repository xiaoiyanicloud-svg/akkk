module.exports=async({B,d,who,say,txt,wait,el,click,seen,net,page,shot,desk,login,save,put,inspect,assert})=>{
 const p=await page(who,600,false)
 p.setDefaultTimeout(12000)
 await login(p)
 if(await el(p,'继续建档').isVisible()){
   await click(p,'继续建档');await seen(p,'清除续办位置');await click(p,'清除续办位置');await wait(p,700)
 }
 await click(p,'发布新产品');await seen(p,'选择文件')
 const item=(name,title)=>({name,mimeType:'text/plain',buffer:Buffer.from('型号：CP-39\n产品说明书｜'+title+'｜在外盒核对标记。')})
 let paused
 const controller=await p.context().newCDPSession(p)
 await controller.send('Fetch.enable',{patterns:[{urlPattern:'*/api/v1/merchant/sources',requestStage:'Request'}]})
 controller.on('Fetch.requestPaused',event=>{
  if(event.request.method==='POST'&&!paused)paused=event.requestId
  else controller.send('Fetch.continueRequest',{requestId:event.requestId}).catch(()=>{})
 })
 await p.locator('.wizard input[type=file]').first().setInputFiles([item('选择时取消.txt','说明卡'),item('下一份.txt','序列号')])
 await seen(p,'取消本件');await wait(p,200);assert(paused)
 await shot(p,'30-cancel-queue',desk)
 await click(p,'取消本件')
 await controller.send('Fetch.failRequest',{requestId:paused,errorReason:'Aborted'}).catch(()=>{})
 await seen(p,'仅重试这份');await seen(p,'选择文件')
 assert((await txt(p)).includes('已取消传输'));assert((await txt(p)).includes('本次整理 1/16'))
 await controller.send('Fetch.disable');await controller.detach()
 await shot(p,'30-cancel-continue',desk)
 const retry=net(p,'/sources');await click(p,'仅重试这份')
 assert.equal((await retry).status(),200);await seen(p,'本次整理 2/16 件')
 say('cancel',{cancelled:true,othersReceived:1,afterRetry:2})
 const ack=await p.context().newCDPSession(p)
 let status
 await ack.send('Fetch.enable',{patterns:[{urlPattern:'*/api/v1/merchant/sources',requestStage:'Response'}]})
 ack.on('Fetch.requestPaused',event=>{
  status=event.responseStatusCode
  ack.send('Fetch.failRequest',{requestId:event.requestId,errorReason:'Failed'}).catch(()=>{})
 })
 await put(p,[item('回执未达.txt','贴纸')])
 await seen(p,'仅重试这份');assert.equal(status,200);await ack.send('Fetch.disable')
 await save(p)
 const follow=await page(who,600)
 await follow.goto(B+'/guides');await click(follow,'继续建档');await seen(follow,'选择文件');await wait(follow)
 const notice=await txt(follow)
 assert(notice.includes('已按回执找回 1 件')&&notice.includes('本次整理 2/16'))
 await shot(follow,'31-recovered',desk)
 await click(follow,'从本店收件箱选择')
 await follow.locator('.lreading button').filter({hasText:'回执未达.txt'}).click()
 await seen(follow,'本次整理 3/16 件')
 const parsed=await inspect(follow)
 assert.equal(parsed.targets.length,3)
 say('reconcile',{confirmed:status,recovered:1,selectedAfterReload:2,explicitlyAdded:1,parsed:3})
 await shot(follow,'31-confirmed',[600,900]);await save(follow)
}
