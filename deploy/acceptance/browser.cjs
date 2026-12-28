// 合成回环专用。HTTPS 证书链由 verify.py 单独校验。
const {chromium}=require('../../output/commercial-20261228/lab/node_modules/playwright-core')
const fs=require('node:fs'),assert=require('node:assert/strict')
const root=__dirname+'/../../output/environment-20261228/'
const read=n=>JSON.parse(fs.readFileSync(root+'private/'+n+'.json'))
const state=read('state'), record=state['Q7-A']
const admin='https://admin.localhost:18443', qr='https://qr.localhost:18443/g/'+record.entry
async function run(){
  const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',
    args:['--disable-background-networking','--no-proxy-server','--host-resolver-rules=MAP *.localhost 127.0.0.1']})
  const errors=[]
  try {
    const ctx=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:900,height:1000},locale:'zh-CN'})
    await ctx.route('**/*',r=>/^(https:\/\/(admin|app|qr|ops)\.localhost:18443\/|blob:|data:)/.test(r.request().url())?r.continue():r.abort())
    ctx.setDefaultTimeout(10000)
    ctx.on('page',p=>p.on('pageerror',e=>errors.push(e.message)))
    ctx.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+new URL(r.url()).pathname)})
    const p=await ctx.newPage()
    await p.goto(admin+'/')
    const login=await p.evaluate(async body=>{
      const r=await fetch('/api/merchant/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
      if(!r.ok)return r.status
      const {access_token:token,user,merchant}=await r.json()
      localStorage.setItem('akkk_merchant_auth_v2',JSON.stringify({token,user,merchant}))
      return r.status
    },{username:state.prefix+'owner',password:read('credentials').owner})
    assert.equal(login,200)
    await p.goto(admin+'/guides')
    await p.getByLabel('选择机型').selectOption(record.pid)
    const link=p.locator('a[href="'+qr+'"]:visible').first()
    await link.waitFor()
    console.log('PASS merchant link',await link.innerText(),qr)
    await p.screenshot({path:root+'merchant.png'})
    const response=ctx.waitForEvent('response',r=>r.url().includes('/api/h5/models/'+record.pid+'/published')&&r.status()===200)
    const [buyer]=await Promise.all([ctx.waitForEvent('page'),link.click()])
    await buyer.setViewportSize({width:390,height:844})
    await buyer.waitForURL('https://app.localhost:18443/s/'+record.pid+'/tasks?**')
    assert.equal(new URL(buyer.url()).searchParams.get('entry'),record.entry)
    assert.equal((await (await response).json()).event_id,record.event)
    await buyer.getByText(/Q7/).first().waitFor()
    await buyer.screenshot({path:root+'buyer.png'})
    console.log('PASS QR -> H5',record.event)
    await p.goto(admin+'/stickers')
    await p.getByLabel('选择机型').selectOption(record.pid)
    await p.locator('a[href^="'+qr+'"]:visible').first().waitFor()
    await p.screenshot({path:root+'sticker.png'})
    assert.deepEqual(errors,[])
    console.log('PASS sticker URL and zero page/response errors')
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e.message);process.exitCode=1})
