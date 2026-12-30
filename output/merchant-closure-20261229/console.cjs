const {chromium}=require('playwright-core'),fs=require('node:fs'),assert=require('node:assert/strict')
const cfg=JSON.parse(fs.readFileSync(0,'utf8'))
const addr='http://127.0.0.1:19629',base=addr+'/sys-admin/'
;(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking']})
 try{
  const p=await browser.newPage({viewport:{width:1440,height:900}})
  p.setDefaultTimeout(7000)
  const errors=[],requests=[]
  await p.route('**/*',r=>r.request().url().startsWith(addr+'/')?r.continue():r.abort())
  p.on('response',r=>{if(r.status()>=500)errors.push(r.status())})
  p.on('request',r=>{if(r.method()==='POST')requests.push(new URL(r.url()).pathname)})
  await p.goto(base)
  await p.locator('input[name=username]').fill(cfg.admin)
  await p.locator('input[name=password]').fill(cfg.pwd)
  await p.locator('button[type=submit]').click()
  await p.locator('a[href*="/sys-admin/"][href$="/list"]').first().waitFor()
  const urls=await p.locator('a[href*="/sys-admin/"][href$="/list"]').evaluateAll(xs=>[...new Set(xs.map(a=>a.href))])
  assert.equal(urls.length,6)
  for(const [i,url] of urls.entries()){
   assert(url.startsWith(base))
   const response=await p.goto(url);assert.equal(response.status(),200)
   const rows=p.locator('table tbody tr')
   await p.locator('table').first().waitFor()
   const actual=await rows.count()
   assert.equal(actual,cfg.counts[i])
   assert.equal(await p.locator('a[href*="/create"],a[href*="/edit/"],a[href*="/details/"],a[href*="/export"],#action-delete').count(),0)
   const body=await p.locator('table').innerText()
   assert(!/password_hash|access_token|device_fp_hash|config_json|request_key|contact_phone|handoff_summary|claim_code|manifest_digest/.test(body))
   if(i===5&&actual>0){
    assert(body.includes('sticker:'));assert(!body.includes('trial_session'))
   }
   if(cfg.search[i]!==null){
    const input=p.locator('#search-input')
    await input.fill(cfg.search[i])
    assert.equal(await input.inputValue(),cfg.search[i])
    if(actual===0)await input.press('Enter')
    else await p.locator('#search-button').click()
    await p.waitForURL(u=>u.searchParams.get('search')===cfg.search[i])
    if(actual>0){
     assert(await rows.count()>0)
     for(const row of await rows.allInnerTexts())assert(row.includes(cfg.search[i]))
    }else assert.equal(await rows.count(),0)
    await p.locator('#search-reset').click()
    await p.waitForURL(u=>!u.searchParams.get('search'))
    assert.equal(await rows.count(),actual)
   }else assert.equal(await p.locator('#search-input').count(),0)
   console.log('PASS',cfg.tag,new URL(url).pathname,actual,'rows',cfg.search[i]===null?'read only':'read, search, reset')
  }
  await p.locator('a[href$="/logout"]').first().click()
  await p.locator('input[name=username]').waitFor()
  await p.goto(urls[0]);await p.locator('input[name=username]').waitFor()
  assert.equal(await p.locator('table').count(),0)
  assert.equal(errors.length,0);assert.deepEqual(requests,['/sys-admin/login'])
  await p.waitForLoadState('networkidle')
  await p.close()
  console.log('PASS',cfg.tag,'登录、六个只读视图、五个搜索入口，退出后返回登录页')
 }finally{await browser.close()}
})().catch(e=>{console.error(e.name,e.message.split('\n')[0].slice(0,125),e.stack.split('\n').filter(x=>x.includes('console.cjs')).slice(-2));process.exitCode=1})
