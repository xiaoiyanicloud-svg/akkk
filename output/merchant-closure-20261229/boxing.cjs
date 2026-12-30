// 用新空店复测最终版，不读前七店的稿件或回执。
module.exports=async tools=>{
 const {B,who,load,store,lab,say,wait,el,click,seen,net,page,shot,desk,mobile,login,ops,onboard,save,put,inspect,assert}=tools
 const fs=require('node:fs'),path=require('node:path')
 assert.equal(who,'boxing')
 const exists=name=>fs.existsSync(path.join(lab,name+'.json'))
 if(!exists('boxing-start')){
   const op=await page('ops',900,false)
   await ops(op);await onboard(op,who);store('boxing-start',true)
 }
 if(!exists(who+'-published')){
   const p=await page(who,600,false);await login(p)
   await p.goto(B+'/guides');await seen(p,'发布新产品')
   if(!exists('boxing-draft')){
     await click(p,'发布新产品');await seen(p,'选择文件')
     const source=(name,text)=>({name:name+'.txt',mimeType:'text/plain',buffer:Buffer.from(text)})
     const original=[
       '品牌：合成演练','产品名称：桌面教具','型号：PH-57',
       '开箱清单：主体组件（管线、接头出厂已接好）、定位卡 5 枚、说明卡',
       '说明书｜管长｜60 英寸',
       '使用教程｜核对定位卡｜本步使用定位卡 4 枚，请按圆形标记核对。｜四处标记均能看清。',
       '随箱清单：扳手随替换滤芯提供。'
     ].join('\n')
     const entries=[source('出厂原文',original),source('管长英文','Model: PH-57\nManual|Tube Length|60 in'),
       source('管长德文','Modell: PH-57\nHandbuch|Schlauchlänge|60 Zoll'),
       source('包装待核','型号：PH-57\n包装：C\n随箱清单：700 mm 料管')]
     await put(p,entries)
     const data=await inspect(p)
     assert.equal(data.targets.length,3)
     assert.equal(data.comparisons[0].total,3);assert(!data.comparisons[0].conflict)
     assert.equal(data.conflicts.length,0)
     assert.equal(data.notices.filter(s=>s.includes('整机通用')).length,2)
     await click(p,'全部设为买家查看 + 小灵引用')
     await shot(p,'81-quantity-source',desk)
     const write=net(p,'/guide-intake/adopt')
     await click(p,'保存为产品私稿')
     const draft=await (await write).json()
     assert(draft.product_id,draft.detail)
     assert(draft.targets.every(t=>t.valid&&!t.approved))
     store('boxing-draft',draft)
     await save(p)
     say('quantities',{kept:draft.targets.map(t=>t.title),held:2,conflicts:0,repeatLengths:data.comparisons[0].total})
   }else await click(p,'维护本款指南')
   await require('./publish.cjs')({...tools,current:p,prefix:'81',code:'PH-57'})
 }
 const read=load('boxing-public1'),{href,receipt}=load('boxing-published')
 const targets=read.directory.targets
 const formatted=JSON.stringify(targets)
 assert(targets.length===3&&['60 英寸','定位卡 5 枚','定位卡 4 枚'].every(value=>formatted.includes(value)))
 for(const excluded of ['备用','扳手','700 mm','Tube Length','Schlauchlänge','layout_check','binding_id'])assert(!formatted.includes(excluded))
 const b=await page('fresh',390,false)
 await b.goto(href);await b.locator('.chapter').first().waitFor()
 await click(b,'安装教程');await wait(b,400)
 if(!await b.locator('.target-view').count())await b.locator('.ling-list .ling-row').filter({hasText:'开箱清单'}).first().click()
 await seen(b,'核对预装')
 assert.equal(await b.locator('.check-line').count(),3)
 await shot(b,'82-kit',mobile)
 await click(b,'核对预装')
 await seen(b,'请在已装好的组件上核对，不用拆下或另找散件。')
 await shot(b,'82-installed',mobile);await click(b,'已核对，回到清单')
 await b.locator('.check-line .ling-row[aria-pressed=true]').waitFor()
 await b.goto(href);await b.locator('.chapter').first().waitFor();await click(b,'补件')
 await seen(b,'已预装，请在组件上核对');await shot(b,'82-contact',mobile)
 say('M04-M06-h5',{event:receipt.publication.event_id,items:3,bundled:5,used:4,inch:60,preassembled:true,extraLooseItems:0,guessedReserve:false})
}
