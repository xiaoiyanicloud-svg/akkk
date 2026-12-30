module.exports=async({B,who,load,lab,say,txt,wait,el,click,seen,net,page,shot,desk,login,guides,put,inspect,assert})=>{
 assert.equal(who,'intake')
 const open=async()=>{const p=await page(who,900);await guides(p);await click(p,'发布新产品');await seen(p,'选择文件');return p}
 const p=await open()
 const upload=[]
 p.on('response',r=>{if(r.request().method()==='POST'&&r.url().endsWith('/sources'))upload.push(r.status())})
 await put(p,[{name:'合成大文档.txt',mimeType:'text/plain',buffer:Buffer.alloc(19925346,'z')},{name:'损坏.png',mimeType:'image/png',buffer:Buffer.from('bad')}])
 await seen(p,'仅重试这份')
 await shot(p,'77-large',desk);say('M01',{bytes:19925346,status:upload,retry:await el(p,'仅重试这份').isVisible()})
 assert.deepEqual(upload,[200,400])
 const s=await open()
 await put(s,Array.from({length:6},(_,i)=>({name:'机型'+(i+1)+'.txt',mimeType:'text/plain',buffer:Buffer.from('型号：BR-0'+(i+1)+'\n产品说明书｜标识位置｜外壳上的图案为'+['圆','方','三角','六角','菱','五角'][i]+'形。')})))
 const a=await inspect(s)
 assert.equal(a.models.length,6);await shot(s,'77-six',desk)
 const step=net(s,'/guide-intake/inspect')
 await s.getByRole('button',{name:/只做 BR-02/}).click()
 const b=await (await step).json()
 say('M07',{selected:b.selected,targets:b.targets.map(t=>t.summary)})
 assert(b.targets.length===1&&b.targets[0].summary.includes('方形'))
 await shot(s,'77-only',desk)
}
