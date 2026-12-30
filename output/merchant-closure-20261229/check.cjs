// 只读本地验收图册。校验筛选、翻页、原图和窄屏布局。
const { chromium }=require('playwright-core')
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs')
const {pathToFileURL}=require('node:url')
const count=require('./screen-counts.json')
assert.equal(count.main,737)
assert.equal(count.legacy,34)
assert.equal(count.release,21)
const current=pathToFileURL(path.join(__dirname,'gallery.html')).href
;(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking']})
 try{
  const p=await browser.newPage(),errors=[],remote=[]
  p.on('pageerror',error=>errors.push(error.message))
  p.on('request',req=>{if(!req.url().startsWith('file:'))remote.push(req.url())})
  p.setDefaultTimeout(6500)
  await p.context().setOffline(true)
  const check=async w=>{
   const b=await p.evaluate(()=>[document.documentElement.scrollWidth,innerWidth])
   assert.deepEqual(b,[w,w])
  }
  await p.goto(current)
  assert.equal(await p.locator('.compare').count(),10)
  for(const w of [320,390,600,768,899,900,1440]){
   await p.setViewportSize({width:w,height:900});await check(w)
   await p.locator('.pair button').first().click()
   await p.locator('dialog').waitFor()
   const img=p.locator('#large')
   await img.evaluate(el=>el.decode());assert.equal(await img.evaluate(el=>el.naturalWidth),600)
   await p.keyboard.press('ArrowRight');await img.evaluate(el=>el.decode())
   assert((await p.locator('#title').innerText()).includes('整改后'))
   await check(w)
   await p.keyboard.press('Escape')
   await p.locator('#allTab').click()
   await p.locator('#reset').click()
   assert.equal(await p.locator('#cards button').count(),24)
   await p.locator('#size').selectOption('600')
   await p.locator('#area').selectOption({label:'四栏与换版'})
   await p.locator('#query').fill('新旧依据')
   assert.equal(await p.locator('#cards button').count(),1)
   await check(w)
   await p.locator('#cards button').click();await img.evaluate(el=>el.decode())
   assert((await p.locator('#original').getAttribute('href')).endsWith('34-compare-600.png'))
   await p.locator('#close').click()
   await p.locator('#query').fill('不存在的样本')
   assert.equal(await p.locator('#cards button').count(),0)
   await p.locator('#pairTab').click()
   console.log('PASS',w,'px · 离线对照、放大、翻页、退出、模块＋宽度＋关键词筛选与空状态')
  }
  await p.goto(current+'#83-read')
  // file 协议页内切换锚点不触发脚本初始化，按分享直达重新加载。
  await p.reload()
  assert.equal(await p.locator('#cards button').count(),3)
  await p.locator('#reset').click()
  while(await p.locator('#more').isVisible())await p.locator('#more').click()
  assert.equal(await p.locator('#cards button').count(),count.screens)
  const all=await p.locator('#cards img,.pair img').evaluateAll(tags=>tags.map(i=>i.getAttribute('src')))
  assert.equal(all.length,count.screens+20)
  for(const name of all)assert(fs.existsSync(path.join(__dirname,name)))
  const decoded=await p.evaluate(async()=>{
   let n=0
   const images=Array.from(document.querySelectorAll('#cards img,.pair img'))
   for(let start=0;start<images.length;start+=16){
    await Promise.all(images.slice(start,start+16).map(async i=>{const img=new Image();img.src=i.src;await img.decode();if(img.naturalWidth)n++}))
   }
   return n
  })
  assert.equal(decoded,count.screens+20);assert.equal(errors.length,0);assert.equal(remote.length,0)
  console.log('PASS 图册直达、分页，'+count.screens+' 张截图、20 幅对照全部解码，无远端请求或脚本错误')
  const ext=require('./extension-counts.json')
  await p.goto(pathToFileURL(path.join(__dirname,'extension.html')).href)
  const prev=await p.getByText('主图册',{exact:true}).getAttribute('href')
  assert.equal(prev,'gallery.html')
  for(const w of [320,600,900,1440]){
   await p.setViewportSize({width:w,height:860})
   await p.locator('#reset').click()
   await p.locator('#area').selectOption({label:'混合发布'})
   await p.locator('#query').fill('AU-7')
   assert.equal(await p.locator('#cards button').count(),2)
   await p.locator('#cards button').first().click()
   await p.locator('#large').evaluate(i=>i.decode())
   await p.keyboard.press('Escape');await check(w)
  }
  await p.locator('#reset').click()
  while(await p.locator('#more').isVisible())await p.locator('#more').click()
  const extras=await p.locator('#cards img').evaluateAll(async tags=>{
   for(const i of tags){const v=new Image();v.src=i.src;await v.decode();if(!v.naturalWidth)throw Error(i.src)}
   return tags.length
  })
  assert.equal(extras,ext.screens);assert.equal(remote.length+errors.length,0)
  console.log('PASS 扩展图册 320/600/900/1440px、混合发布检索、'+extras+' 张全解码，无远端请求或脚本错误')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
