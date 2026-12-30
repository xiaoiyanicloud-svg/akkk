module.exports=async tools=>{
 const {A,B,who,load,file,say,txt,wait,el,click,seen,net,page,shot,desk,guides,put,inspect,assert}=tools
 const open=async()=>{const p=await page(who,600);await guides(p);await click(p,'发布新产品');await seen(p,'选择文件');return p}
 const p=await open()
 await click(p,'哪些内容能在本地整理？')
 await shot(p,'78-read-limits',[600,900]);await click(p,'哪些内容能在本地整理？')
 await put(p,['图文反序.pdf','面板.png','面板二.png'])
 await p.locator('.lcell').filter({hasText:'面板.png'}).getByText('预览',{exact:true}).click()
 await seen(p,'下一张');await click(p,'下一张');await seen(p,'上一张')
 await p.locator('dialog[open]').getByText(/面板二.png/).waitFor()
 await shot(p,'78-group',[600,900]);await click(p,'上一张')
 await p.locator('dialog[open]').getByText(/面板.png/).waitFor();await click(p,'返回')
 say('M05-group',{previous:true,next:true})
 const headers=net(p,'/guide-intake/inspect')
 const result=await inspect(p)
 const req=(await headers).request()
 const f=result.files.find(x=>x.name.endsWith('.pdf'))
 assert.equal(f.read_pages.length,37);assert.deepEqual(f.visual_pages,[37])
 assert.equal(result.targets.length,1);assert.equal(result.targets[0].steps.length,2)
 await seen(p,'对照图文顺序')
 const download=p.waitForEvent('download')
 await click(p,'下载原件核对')
 const pdf=await download
 assert.equal(pdf.suggestedFilename(),'图文反序.pdf')
 const fs=require('node:fs')
 assert(fs.readFileSync(await pdf.path()).equals(fs.readFileSync(file('图文反序.pdf'))))
 assert(await el(p,'保存为产品私稿').isDisabled())
 const rejected=[]
 for(const checks of [undefined,{[f.binding_id]:[36]}]){
   const r=await p.request.post(A+'/api/v1/merchant/guide-intake/adopt',{
     headers:{Authorization:await req.headerValue('Authorization')},data:{
       ...req.postDataJSON(),name:'演练机',brand:'合成测试',model_code:result.selected,digest:result.digest,
       targets:result.targets.map(t=>({...t,visibility:[]})),layout_checks:checks,request_key:require('node:crypto').randomUUID()}})
   const body=await r.json()
   assert.equal(r.status(),422,body.detail)
   assert(body.detail.includes('原图'),JSON.stringify(body.detail))
   rejected.push(r.status())
 }
 await shot(p,'78-order-blocked',desk)
 await click(p,'核对整理结果');await shot(p,'78-order-locate',[600,900]);await click(p,'返回上一步')
 say('M02-inconsistent',{located:f.visual_pages,downloadBytes:f.bytes,disabled:true,rejected})
 const b=await open()
 await put(b,[{name:'B版.txt',mimeType:'text/plain',buffer:Buffer.from('型号：PW-08\n包装：B\n随箱清单：520 mm 料管')},
              {name:'C版.txt',mimeType:'text/plain',buffer:Buffer.from('套餐：C\n型号：PW-08\n随箱清单：580 mm 料管、700 mm 料管')},
              {name:'整机.txt',mimeType:'text/plain',buffer:Buffer.from('型号：PW-08\n随箱清单：主体组件（进水管、接头出厂已接好）、说明卡\n随箱清单：扳手随替换滤芯提供。')}])
 const ab=await inspect(b)
 assert.equal(ab.targets.length,1)
 assert.equal(ab.notices.filter(s=>s.includes('整机通用')).length,3)
 assert.deepEqual(ab.targets[0].steps.map(x=>x.title),['主体组件（进水管、接头出厂已接好）','说明卡'])
 say('M03-M06',{held:3,kept:ab.targets[0].steps.map(x=>x.title)})
 await shot(b,'78-packs',desk)
 const s=await open()
 await put(s,['图文已核.pdf'])
 const good=await inspect(s)
 assert.deepEqual(good.files[0].visual_pages,[37])
 await s.getByRole('checkbox',{name:/我已对照原图/}).click()
 const write=net(s,'/guide-intake/adopt')
 await click(s,'保存为产品私稿')
 const draft=await (await write).json()
 assert(draft.product_id,draft.detail)
 assert.deepEqual(draft.targets[0].checked_pages,[37]);assert(!draft.targets[0].approved)
 await seen(s,'逐项核准')
 await s.locator('.check-item button').first().click()
 await s.getByText(/建稿时已人工对照/).waitFor()
 await shot(s,'78-order-reviewed',[600,900])
 say('M02-consistent',{checked:draft.targets[0].checked_pages,approved:draft.targets[0].approved,trial:draft.can_trial})
}
