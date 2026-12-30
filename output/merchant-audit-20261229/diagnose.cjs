const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const d=__dirname+'/lab/regression/lab/'
const config=require(d+'http-session.json'),views=require(d+'views-'+config.prefix+'.json')
async function run(){
 const c=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking']})
 try{
   for(const url of ['http://127.0.0.1:15293/g/'+views.Q7.entry,'http://127.0.0.1:15294/']){
     const p=await c.newPage()
     await p.route('**/*',r=>/^(http:\/\/127\.0\.0\.1:(15293|15294|18248)\/|blob:|data:)/.test(r.request().url())?r.continue():r.abort())
     p.on('console',m=>{if(['error','warning','debug'].includes(m.type()))console.log('log',m.text().slice(0,150))})
     const started=new Set(),done=[]
     p.on('request',r=>started.add(r.url()))
     p.on('requestfinished',r=>{started.delete(r.url());done.push(new URL(r.url()).pathname)})
     p.on('pageerror',e=>console.log('js',e.message.slice(0,160)))
     p.on('response',r=>{if(r.status()>=300)console.log('resp',r.status(),new URL(r.url()).pathname.slice(0,120))})
     p.on('requestfailed',r=>console.log('fail',new URL(r.url()).pathname.slice(0,140),r.failure()?.errorText))
     await p.goto(url,{timeout:19000})
     await p.waitForTimeout(2200)
     console.log('state',new URL(p.url()).pathname,(await p.locator('body').innerText()).slice(0,60),await p.evaluate(()=>({app:document.querySelector('#app')?.innerHTML.slice(0,120),n:document.scripts.length,lang:document.title})),[...started].map(x=>new URL(x).pathname).slice(0,12),done.length,done.slice(-12))
   }
 }finally{await c.close()}
}
run()
