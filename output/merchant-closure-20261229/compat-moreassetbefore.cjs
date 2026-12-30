module.exports=async({A,B,H,d,page,txt,el,click,net,login,wait,seen,picture,assert})=>{
 const p=await login('labcase')
 await p.goto(B+'/guides?product=draftwater&section=settings')
 await seen(p,'添加服务说明')
 const buttons=()=>p.locator('button:visible').evaluateAll(bs=>bs.map(b=>b.title||b.ariaLabel||b.innerText.trim()).filter(Boolean).slice(-65).join(' · '))
 const fields=()=>p.locator('input:visible,textarea:visible').evaluateAll(bs=>bs.map(b=>b.placeholder||b.name||b.ariaLabel||b.type).join(' · '))
 const path=require('node:path')
 const file=x=>path.join(__dirname,'lab','files',x)
 await p.getByRole('button',{name:/安装步骤/}).first().click()
 await p.getByRole('button',{name:/核对底座/}).first().click()
 await click(p,'图文与视频')
 const images=p.locator('input[type=file][accept="image/*"]').first()
 const upload=async(sel,fn,tail)=>{
  const [res]=await Promise.all([net(p,tail),sel.setInputFiles(fn)])
  assert.equal(res.status(),200)
  const url=(await res.json()).url
  assert(url.startsWith('/cdn/merchant/'))
  return url
 }
 const thumb=await upload(images,file('面板.png'),'/media/upload')
 const clip=await upload(p.locator('input[type=file][accept*=mp4]').first(),path.join(__dirname,'lab','synthetic.mp4'),'/media/video')
 await wait(p,700)
 const read=async(s)=> (await p.request.get(A+s)).status()
 console.log('未保存的合成图片、视频，无登录读取',await read(thumb),await read(clip))
 assert.equal(await read(thumb),200)
 assert.equal(await read(clip),200)
 await picture(p,'mediaearly',[900])
}
