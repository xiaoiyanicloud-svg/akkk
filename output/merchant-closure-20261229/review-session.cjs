// 临时窗口仅访问本轮的三个回环地址，禁止外发。关闭主窗口即结束这一轮。
const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const path=require('node:path')
const sandbox=require('./lab/local.json')
const sites=['http://127.0.0.1:18629','http://127.0.0.1:15629','http://127.0.0.1:15630']
assert.deepEqual([sandbox.api,sandbox.admin,sandbox.h5],sites)
const mode=process.argv[2]
assert(['participant','check'].includes(mode))
;(async ()=>{
  const test=mode==='check'
  const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',
    headless:test,args:['--disable-background-networking']})
  try{
    const ctx=await browser.newContext({
      locale:'zh-CN',viewport:test?{width:900,height:800}:null,serviceWorkers:'block',
      storageState:path.join(__dirname,'lab','natural.state.json'),
    })
    await ctx.route('**/*',r=>{
      const url=new URL(r.request().url())
      return sites.includes(url.origin)||['blob:','data:'].includes(url.protocol)?r.continue():r.abort()
    })
    const p=await ctx.newPage()
    const closed=new Promise(done=>{
      p.once('close',done)
      browser.once('disconnected',done)
    })
    const response=p.waitForResponse(r=>new URL(r.url()).pathname==='/api/v1/merchant/workspace' && r.request().method()==='GET')
    await p.goto(sites[1]+'/guides')
    const data=await (await response).json()
    assert.equal(data.guide_release_enabled,true)
    assert.deepEqual(data.products,[])
    const start=p.getByText('发布新产品',{exact:true}).first()
    await start.waitFor()
    if(test){
      await start.click()
      await p.getByRole('button',{name:'选择文件'}).waitFor()
      const mix=['随箱说明.docx','资料附图.png','产品图.png'].map(name=>path.resolve(__dirname,'练习资料','甲',name))
      await p.locator('.wizard input[type=file]').first().setInputFiles(mix)
      await p.getByText(/资料附图.png.*图片无法读取/).first().waitFor()
      await p.getByText(/本次整理.*2\/16/).first().waitFor()
      await p.getByText('重新选文件',{exact:true}).first().waitFor()
      await p.close()
    }
    await closed
  }finally{
    if(browser.isConnected())await browser.close()
  }
})().catch(error=>{console.error('复核窗口异常',error.name);process.exitCode=1})
