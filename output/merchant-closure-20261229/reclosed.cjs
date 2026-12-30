// 恢复默认门禁，核对候选写入、现场恢复能力和已签原码的读取。
module.exports=async({A,who,load,say,wait,click,seen,net,page,shot,desk,mobile,guides,assert})=>{
 const p=await page(who,900);await guides(p)
 const draft=net(p,'/guide-draft','GET');await click(p,'维护本款指南')
 const rr=await draft,d=await rr.json()
 assert.equal(d.can_trial,false)
 assert(!d.pending_trial)
 await seen(p,'逐项核准');await wait(p,300)
 await shot(p,'83-default',desk)
 const live=load('revise-public3'),r=load('revise-published'),pid=r.receipt.publication.product_id
 assert(pid&&live.event_id)
 const blocked=await p.request.post(A+'/api/v1/merchant/products/'+pid+'/candidates',{
   headers:{Authorization:await rr.request().headerValue('Authorization')},
   data:{base_event_id:live.event_id,request_key:require('node:crypto').randomUUID(),retain_from_base:true,
    selected_items:live.directory.targets.map(t=>({item_id:t.item_id,rev:t.rev,audience_keys:[live.audience_key]}))}})
 const detail=(await blocked.json()).detail
 say('default-write',{status:blocked.status(),detail})
 assert.equal(blocked.status(),422)
 assert.match(detail,/尚不支持新版指南试走与签发/)
 const b=await page('default-buyer',390,false)
 const read=net(b,'/published','GET'),scan=net(b,'/events')
 await b.goto(r.href)
 const v=await (await read).json(),t=await (await scan).json()
 assert.equal(v.release_no,3);assert.equal(v.event_id,live.event_id)
 assert.equal(v.directory.targets.length,4)
 await b.getByText(/问小灵/).first().waitFor();await wait(b,300)
 await shot(b,'83-read',mobile)
 say('reclosed',{can_trial:d.can_trial,pending:!!d.pending_trial,version:v.release_no,event:v.event_id,targets:v.directory.targets.length,scan:t.reason})
}
