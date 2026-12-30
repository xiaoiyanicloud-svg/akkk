// 在 finance 独立副本启动后执行。乱序只延迟已返回的真实响应，不提供替代业务数据。
const { chromium } = require('./lab/node_modules/playwright-core')
const assert = require('node:assert/strict')
const dimensions={codes:[540,584,540],verify:[540,584,540],outcome:[655,695,655],'not-found':[540,584,540],money:[640,681,640]}
const widths=[900,600,1440]
const capture=async (p,scene)=>{
  for(const [i,width] of widths.entries()){
    await p.setViewportSize({width,height:(()=>{const fs=require('fs'),ref=__dirname+'/../../docs/prototypes/ling/screens/'+scene+'-'+width+'.png';return fs.existsSync(ref)?fs.readFileSync(ref).readUInt32BE(20):dimensions[scene][i]})()})
    await shot(p,scene+'-'+width)
  }
}
const host = 'http://127.0.0.1:15296'
const seed = require('./lab/scripts/seeds/purespring.json')
const login = (ctx, username) => ctx.request.post(host+'/api/merchant/login', {
  data: { username, password: seed.users[0].password },
})
const wait = ms => new Promise(resolve => setTimeout(resolve, ms))
const forbidden = ['unit_save_cost','device_fp_hash','return_loss_avoided','spare_part_cost','net_saved_amount','financial_basis']
const input = p => p.getByPlaceholder(/口令/).filter({visible:true}).first()
const btn = (p,name) => p.getByRole('button',{name,exact:true}).filter({visible:true}).first()
const find = (p,txt) => p.getByText(txt,{exact:true}).filter({visible:true}).first()
const click = async (p,txt) => find(p,txt).click()
const shot = async (p,label) => {
  await p.waitForTimeout(305)
  const widths = await p.evaluate(() => [innerWidth, document.documentElement.scrollWidth])
  assert.equal(widths[0], widths[1])
  await p.screenshot({path: __dirname+'/actual/'+label+'.png', animations:'disabled'})
  console.log(label, widths)
}
async function run() {
  const browser = await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking']})
  const pages = []
  const errors = []
  async function open(name, width) {
    const ctx = await browser.newContext({viewport:{width,height:865},locale:'zh-CN',permissions:[]})
    await ctx.route('**/*',route=>route.request().url().startsWith(host+'/') ? route.continue() : route.abort())
    const p = await ctx.newPage()
    p.setDefaultTimeout(20000)
    p.on("response", r=>{if (r.status()>=400) console.log("浏览器",r.status(),new URL(r.url()).pathname)})
    p.on("requestfailed",r=>console.log("请求未完成",new URL(r.url()).pathname,r.failure()))
    pages.push(p)
    p.on('pageerror',e=>errors.push(e.message))
    const auth = await login(ctx, name)
    assert.equal(auth.status(), 200)
    const {access_token:token,user,merchant} = await auth.json()
    if (user.role === 'cs') assert(forbidden.every(k=>!(k in merchant)))
    await ctx.addInitScript(data=>localStorage.setItem('akkk_merchant_auth_v2',JSON.stringify(data)),{token,user,merchant})
    const request = (url,opts={}) => ctx.request.fetch(host+'/api/merchant/'+url,{headers:{Authorization:'Bearer '+token},...opts})
    await p.goto(host+(user.role === 'cs' ? '/' : '/dashboard'),{waitUntil:'domcontentloaded',timeout:45000})
    if (user.role === 'cs') await click(p,'查口令')
    return {p,request}
  }
  try {
    const {p,request} = await open('purespring_cs',600)
    const {p:b} = await open('qa_cs2',900)
    await p.bringToFront()
    assert.equal((await request('dashboard')).status(),403)
    assert.equal((await request('claims/export')).status(),403)
    assert.equal(await p.getByLabel('导出 CSV 对账单').count(),0)
    const pending = await (await request('claims')).json()
    assert.equal(pending.length,5)
    for (const c of pending) assert(c.status==='PENDING' && forbidden.every(k=>!(k in c)))
    console.log('C12 cs dashboard 403 / CSV 403, fields',Object.keys(pending[0]))
    const x = input(p)
    await x.focus()
    let requests = 0
    p.on('request',req=>{if (req.url().includes('/claims/lookup?')) requests++})
    await x.evaluate(el=>{const data=new DataTransfer();data.setData('text/plain','我的口令是 A309 和 B725');el.dispatchEvent(new ClipboardEvent('paste',{clipboardData:data,bubbles:true,cancelable:true}))})
    await btn(p,'A309').waitFor()
    assert.equal(requests,0)
    await capture(p,'codes')
    await p.setViewportSize({width:390,height:844})
    await shot(p,'codes-390')
    await p.setViewportSize({width:1440,height:850})
    await btn(p,'A309').click()
    const verify = (p,code) => btn(p,'确认核销 '+code)
    await click(p,'实拍与备注')
    await p.getByAltText('买家实拍凭证').click()
    await p.getByAltText('买家实拍凭证大图').waitFor()
    await shot(p,'03-camera-1440')
    await p.keyboard.press('Escape')
    assert.equal(await p.getByAltText('买家实拍凭证大图').count(),0)
    await click(p,'收起详情')
    await click(p,'核对实际处理')
    await capture(p,'verify')
    await x.fill('Z990')
    assert.equal(await verify(p,'A309').count(),0)
    await x.press('Enter')
    await p.getByText(/本店未找到唯一申请/).first().waitFor()
    await capture(p,'not-found')
    assert(await x.evaluate(el=>el===document.activeElement && el.selectionStart===0 && el.selectionEnd===4))
    await x.press('Enter')
    await p.waitForTimeout(350)
    assert.equal(await verify(p,'A309').count(),0)
    assert.equal(await find(p,'核对实际处理').count(),0)
    await x.clear()
    assert.equal(await p.getByAltText('买家实拍凭证').count(),0)
    console.log('C11 多码粘贴未请求，选码查询，改输入撤旧单，错误回焦全选；Enter 未核销。')

    let seq=0
    const order=[]
    await p.route('**/api/merchant/claims/lookup?*', async r=>{
      const i=++seq
      const result=await r.fetch()
      await wait([0,1600,1000,0][i]||0)
      order.push(i)
      await r.fulfill({response:result})
    })
    async function query(p,code) {
      const req=p.waitForRequest(r=>r.url().includes('/claims/lookup?code='+code))
      await input(p).fill(code)
      await input(p).press('Enter')
      await req
    }
    for(const code of ['A309','B725','A309']) await query(p,code)
    await find(p,'核对实际处理').waitFor()
    await wait(1900)
    assert.deepEqual(order,[3,2,1])
    await find(p,'核对实际处理').waitFor()
    assert.equal(await x.inputValue(),'A309')
    console.log('C11 A → B → A；回包顺序', order, '最终为 A309。')
    await p.unroute('**/api/merchant/claims/lookup?*')
    await query(b,'A309')
    await find(b,'核对实际处理').waitFor()
    await shot(b,'04-check-900')
    for(const tab of [p,b]) {
      await click(tab,'核对实际处理')
      assert(await verify(tab,'A309').isEnabled())
    }
    const race=await Promise.all([p,b].map(async tab=>{
      const done=tab.waitForResponse(r=>r.url().endsWith('/claims/A309/verify'))
      await verify(tab,'A309').click()
      return (await done).status()
    }))
    assert.deepEqual([...race].sort(),[200,409])
    await p.bringToFront()
    await find(p,'已核销 · 结果待核').waitFor()
    await find(b,'已核销 · 结果待核').waitFor()
    await click(p,'登记后续结果')
    await capture(p,'outcome')
    await p.setViewportSize({width:390,height:844})
    await shot(p,'outcome-390')
    await p.setViewportSize({width:1440,height:850})
    await click(p,'取消')
    console.log('PASS 两位客服并发',race,'登记结果需再次确认，只检查界面回复，不写系统剪贴板')
    for (const code of ['B725','C731','D732','E733']){
      const result=await request('claims/'+code+'/verify',{method:'POST'})
      assert.equal(result.status(),200)
      const c=await result.json()
      assert(c.status==='VERIFIED' && c.outcome==='UNVERIFIED' && c.outcome_at===null && forbidden.every(k=>!(k in c)))
    }
    await p.setViewportSize({width:1440,height:865})
    await query(p,'B725')
    await find(p,'已核销 · 结果待核').waitFor()
    await shot(p,'06-verified-1440')

    const {p:owner,request:ownerReq}=await open('purespring_boss',1440)
    const d=await (await ownerReq('dashboard')).json()
    assert.equal(d.verified_claims_count,5)
    assert.equal(d.intercepted_return_count,0)
    assert.equal(d.pilot_milestone.status,'COLLECTING')
    assert.equal(d.total_spare_cost,null)
    assert.equal(d.hard_net_saved,null)
    assert.deepEqual(d.cs_leaderboard,[])
    const csv=await (await ownerReq('claims/export')).text()
    assert.equal(csv.split('\n').filter(s=>s.includes('结果待核,待核,待核')).length,5)
    await find(owner,'待核').waitFor()
    await capture(owner,'money')
    await owner.setViewportSize({width:390,height:844})
    await shot(owner,'money-390')
    await owner.setViewportSize({width:1440,height:850})
    await owner.getByRole('button',{name:/筛选与报表/}).first().click()
    await shot(owner,'08-report-1440')
    await owner.bringToFront()
    await owner.setViewportSize({width:600,height:840})
    await shot(owner,'report-600')
    await owner.getByRole('button',{name:/返回经营记录/}).first().click()
    await click(owner,'看工单队列')
    await owner.getByRole('button',{name:/A309 .*蓝色/}).first().waitFor()
    await shot(owner,'queue-600')
    await owner.getByRole('button',{name:/A309 .*蓝色/}).first().click()
    await find(owner,'已核销 · 结果待核').waitFor()
    await click(owner,'实拍与备注')
    await shot(owner,'owner-600')
    await click(owner,'当前接待')
    await click(owner,'查口令')
    assert.equal(await input(owner).inputValue(),'')
    assert.equal(await find(owner,'已核销 · 结果待核').count(),0)
    console.log('C12 从看板进入本店工单，明细验证，切页后旧单清空。')
    assert.deepEqual(errors,[])
    console.log('C11、C12 完成。')
  } catch (e) {
    for(const p of pages) console.error((await p.locator('body').innerText()).slice(-470))
    console.error('JS errors', errors)
    throw e
  } finally { await browser.close() }
}
run()
