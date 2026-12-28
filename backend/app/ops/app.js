const main = document.querySelector('main'), alertBox=document.querySelector('#alert')
const nav=document.querySelector('nav'), identity=document.querySelector('#identity')
const key=()=>crypto.randomUUID()
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const time=s=>s?new Date(s).toLocaleString('zh-CN',{hour12:false}):'未登记'
const channel=v=>v==='AMAZON_PURE_SUPPORT'?'仅站内支持':v==='STANDARD_DIRECT'?'直销支持':'渠道待核'
const entryChannels=item=>item.entries.length?[...new Set(item.entries.map(e=>channel(e.channel)))].join(' / '):channel(item.channel)
const titles={queue:'交付队列',inspection:'入口巡检',pilot:'试点复核',quality:'AI 抽查',onboarding:'开通企业'}
let session, epoch=0, search='',filter='all'
function error(err){
  alertBox.hidden=!err
  alertBox.textContent=err?.message||''
}
async function api(path,body){
  const started=session
  const response=await fetch('./api'+path,{method:body?'POST':'GET',cache:'no-store',
    headers:body?{'Content-Type':'application/json','X-Ops-CSRF':session?.csrf||''}:{},
    body:body?JSON.stringify(body):undefined})
  const data=await response.json().catch(()=>({}))
  if(!response.ok){
    if(response.status===401 && session && session===started) login()
    throw new Error(typeof data.detail==='string'?data.detail:'请求未完成，请核对当前状态后再试。')
  }
  return data
}
function login(){
  epoch++
  session=null
  search=''
  filter='all'
  nav.hidden=identity.hidden=true
  main.replaceChildren(document.querySelector('#login').content.cloneNode(true))
  const form=main.querySelector('form')
  form.onsubmit=async e=>{
    e.preventDefault()
    form.querySelector('button').disabled=true
    error()
    try{
      session=await api('/login',Object.fromEntries(new FormData(form)))
      await show()
    }catch(e){form.reset();error(e)}
    finally{form.querySelector('button').disabled=false}
  }
}
identity.querySelector('button').onclick=async()=>{
  try{
    await api('/logout',{})
    history.replaceState(null,'',location.pathname)
    error()
    login()
  }catch(e){error(e)}
}
function go(view,id=''){
  const hash='#'+view+(id?'/'+encodeURIComponent(id):'')
  if(location.hash===hash) show()
  else location.hash=hash
}
function bind(root){
  root.querySelectorAll('[data-go]').forEach(b=>b.onclick=()=>go(b.dataset.go,b.dataset.id))
  root.querySelectorAll('[data-refresh-page]').forEach(b=>b.onclick=()=>show())
}
async function show(){
  if(!session)return login()
  const ticket=++epoch
  const current=()=>epoch===ticket
  error()
  nav.hidden=identity.hidden=false
  identity.querySelector('small').textContent=session.actor+(session.environment==='synthetic'?' · 演练':' · 现场')
  const root=document.createElement('div')
  root.className='stack'
  main.replaceChildren(root)
  root.textContent='正在核对企业与当前版本…'
  try{
    let [view,id='']=location.hash.slice(1).split('/')
    if(!Object.hasOwn(titles,view))view='queue'
    id=decodeURIComponent(id)
    document.title=titles[view]+' · 一物一灵运营台'
    for(const a of nav.querySelectorAll('a')){
      const section=a.getAttribute('href').slice(1).split('/')[0]
      if(section===(view==='onboarding'?'queue':view))a.setAttribute('aria-current','page')
      else a.removeAttribute('aria-current')
      a.href='#'+section
    }
    const {items,updated}=await api('/queue')
    if(!current())return
    const item=items.find(x=>view==='onboarding'?x.merchant_id===id:x.product_id===id)
    if(id&&!item)throw new Error('该企业或机型不在当前队列，请重新选择。')
    const ctx={root,api,esc,key,go,current,item,error:e=>{if(current())error(e)}}
    if(view==='onboarding') opening(ctx)
    else if(!id) list(ctx,items,view,updated)
    else if(view==='inspection') await (await import('./inspection.js')).inspection(ctx,id)
    else if(view==='quality') await (await import('./quality.js')).quality(ctx,id)
    else if(view==='pilot') await pilot(ctx)
    else list(ctx,items,'queue',updated)
    if(current())window.scrollTo(0,0)
  }catch(e){
    if(!current())return
    root.innerHTML='<div class="actions"><button data-go="queue">返回队列</button><button data-refresh-page>重新核对</button></div>'
    bind(root);error(e)
  }
}
function list({root},items,view,updated){
  const queue=view==='queue'
  const groups={all:['全部工作项',()=>true],risk:['需优先处理',i=>i.priority<2],sample:['待核验样贴',i=>i.priority===2],trial:['待复核试点',i=>i.priority===5]}
  if(!queue){search='';filter='all'}
  const applicable=items.filter(r=>queue || (view==='inspection'?r.product_id:r.status==='v1_published'))
  root.innerHTML=`<div class="title"><div><h1>${titles[view]}</h1>
    <small>${queue?new Set(items.map(i=>i.merchant_id)).size+' 家企业 · 按风险和下一步排序':'选择企业与机型，按本次正式范围核对'}</small></div>
    <div class="actions"><button data-refresh-page>刷新状态</button>${queue?'<button data-go="onboarding" class="primary">开通企业</button>':''}</div></div>
    ${queue?'<div class="tiles">'+Object.entries(groups).map(([k,[title,accept]])=>`<button data-group="${k}" aria-pressed="${filter===k}"><small>${title}</small><b>${items.filter(accept).length}</b></button>`).join('')+'</div>':''}
    <section class="panel"><div class="band tools title"><input type="search" placeholder="搜索企业、机型或入口" aria-label="搜索企业、机型或入口" value="${esc(search)}">
    <small>状态核对于 ${esc(time(updated))}</small></div><div id="results"></div></section>`
  const results=root.querySelector('#results')
  function draw(){
    const choices=applicable.filter(r=>groups[filter][1](r) &&
      [r.merchant_name,r.merchant_id,r.code,...r.entries.map(e=>e.token)].join(' ').toLowerCase().includes(search.trim().toLowerCase()))
    results.innerHTML=choices.map(i=>{
      const published=i.status==='v1_published', pid=esc(i.product_id)
      const action=(v,label,id=pid)=>`<button data-go="${v}" data-id="${id}">${label}</button>`
      return `<article class="line" data-product="${pid}" data-org="${esc(i.merchant_id)}">
      <div class="row work">
        <div><strong>${esc(i.merchant_name)} · ${esc(i.code||'未建机型')}</strong>
        <small>企业尾号 ${esc(i.merchant_id.slice(-8))} · ${i.owner?'负责人在用':'无在用负责人'}</small></div>
        <div><span class="tag ${i.priority<2?'urgent':''}">${esc(i.reason)}</span>
        <small>下一步 · ${esc(i.next)}</small></div>
        <div>${published?'第 '+i.release_no+' 版':i.status==='legacy_published'?'历史版本':'暂无有效版'}
        <small>${entryChannels(i)} · ${i.entries.length} 个入口</small></div>
        <div class="actions">${!queue?action(view,titles[view]):i.can_open?action('onboarding','绑定负责人',esc(i.merchant_id)):i.product_id?action('inspection','查看入口')+(published?action('quality','AI 抽查')+action('pilot','试点'): ''):i.owner?'等待商家建档':'请线下核对交接授权'}</div>
      </div>
      <details class="summary"><summary>交付进度与入口</summary>
        <small>企业编号 ${esc(i.merchant_id)} · 最近验样或复核 ${esc(time(i.checked_at))} ${i.pilot_at?'· 试点复核 '+esc(time(i.pilot_at)):''} · 回访时间未约定</small>
        ${i.entries.map(e=>`<small>${esc(e.token)} · ${channel(e.channel)} · ${{active:'在用',reserved:'预留',retired:'已停用'}[e.status]||'待核实'}</small>`).join('')||'<small>还没有登记入口。</small>'}
      </details></article>`
    }).join('')||'<p class="row muted">没有符合条件的工作项。</p>'
    bind(root)
  }
  root.querySelector('input').oninput=e=>{search=e.target.value;draw()}
  root.querySelectorAll('[data-group]').forEach(b=>b.onclick=()=>{
    filter=b.dataset.group
    root.querySelectorAll('[data-group]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)))
    draw()
  })
  draw()
}
function opening({root,item,current}){
  if(item&&!item.can_open)throw new Error('企业已有账号或机型，请返回队列核对。')
  root.innerHTML=`<div class="title"><h1>${item?'绑定首位负责人':'开通独立工作区'}</h1><button data-go="queue">返回队列</button></div>
  <form class="stack" autocomplete="off">
  <section class="panel pad stack"><h2>企业与服务范围</h2>
    <div class="grid"><label>企业名称<input required minlength="2" maxlength="100" name="name" ${item?'readonly':''} value="${esc(item?.merchant_name)}"></label>
    <label>主体核验编号<input name="reference" required pattern="[A-Za-z0-9_\\-]{5,48}" placeholder="使用已核对的唯一编号"></label>
    <label>允许渠道<select name="channel" required>${item?`<option value="${item.channel}">${channel(item.channel)}</option>`:'<option value="">请选择已核实范围</option><option value="AMAZON_PURE_SUPPORT">仅站内支持</option><option value="STANDARD_DIRECT">直销支持</option>'}</select></label>
    <div class="muted">${item?'仅绑定企业 '+esc(item.merchant_id):'同名企业、同款机型各自建档。此操作只开通空白工作区。'}不会复制图片、产品知识或签发许可。</div></div>
  </section>
  <section class="panel pad stack"><h2>首位负责人</h2><div class="grid">
    <label>负责人账号<input name="username" required maxlength="48" minlength="4" placeholder="字母、数字、点、短横线或下划线"></label>
    <label>初始密码<input name="password" type="password" required minlength="10" maxlength="96" autocomplete="new-password" placeholder="至少 10 位，线下安全交接"></label></div>
    ${['已核实企业主体与编号','已核实品牌发布授权和允许渠道','已核实实际业务联系人','已核实负责人身份与本店归属'].map((t,i)=>`<label class="tick"><input type="checkbox" name="${['identity','brand','contact','owner'][i]}" required>${t}</label>`).join('')}
  </section>
  <div class="actions"><button class="primary">核对开通信息</button></div>
  <div class="panel pad stack" hidden id="confirm"><h2>确认开通</h2><p></p><div class="actions"><button class="primary" type="button">确认并开通</button><button type="button">返回修改</button></div></div>
  </form>`
  bind(root)
  const form=root.querySelector('form'), confirm=root.querySelector('#confirm')
  let payload
  function edit(){payload=null;confirm.hidden=true;form.querySelector('button').hidden=false;error()}
  form.oninput=edit
  form.onsubmit=e=>{
    e.preventDefault()
    if(payload)return
    payload={...Object.fromEntries(new FormData(form)),request_key:key(),existing_id:item?.merchant_id||null}
    for(const name of ['identity','brand','contact','owner']) payload[name]=!!payload[name]
    confirm.querySelector('p').textContent=[payload.name,payload.reference,channel(payload.channel),payload.username].join(' · ')
    confirm.hidden=false
    form.querySelector('button').hidden=true
    confirm.scrollIntoView({block:'nearest'})
  }
  const [yes,no]=confirm.querySelectorAll('button')
  no.onclick=edit
  yes.onclick=async()=>{
    if(!payload||yes.disabled)return
    error()
    for(const input of form.elements)input.disabled=true
    try{
      const r=await api('/onboarding',payload)
      if(!current())return
      payload=null
      root.innerHTML=`<h1>开通回执</h1><section class="panel pad stack"><h2>${esc(r.name)}</h2><p>负责人已绑定 · ${channel(r.channel)}</p><small>企业编号 ${esc(r.merchant_id)} · 回执 ${esc(r.receipt)}</small><p>${r.replayed?'已核对原开通回执，未重复开通。当前产品状态请查看交付队列。':'等待商家负责人提交首份依据。当前未签发产品。'}</p><div class="actions"><button class="primary" data-go="queue">返回交付队列</button></div></section>`
      search=r.merchant_id;filter='all';bind(root)
    }catch(e){if(current())error(e)}
    finally{for(const input of form.elements)input.disabled=false}
  }
}
async function pilot({item,root,current}){
  const path='/pilot/'+encodeURIComponent(item.product_id)
  const {latest,event_id}=await api(path)
  if(!current())return
  if(!event_id||event_id!==item.event_id)throw new Error('读取期间正式版本已变化，请重新核对后再登记。')
  const data=latest.data||{}
  const field=(name,text,unit=false,optional=false)=>`<label>${text}<input type="number" name="${name}" min="0" step="${unit?'0.1':'1'}" max="100000" value="${esc(data[name])}" ${optional?'placeholder="尚未核实可留空"':'required'}></label>`
  const select=(name,title,options)=>`<label>${title}<select name="${name}">${Object.entries(options).map(([k,v])=>`<option value="${k}" ${data[name]===k?'selected':''}>${v}</option>`).join('')}</select></label>`
  const tick=(name,title)=>`<label class="tick"><input name="${name}" type="checkbox">${title}</label>`
  const sources=session.environment==='field'?{observed:'已核实现场观察'}:{synthetic:'演练'}
  const decisions={observe:'维持单款观察',entry:'调整入口',guide:'修订指南',support:'改进交接',stop:'停止试点'}
  root.innerHTML=`<div class="title"><div><h1>试点复核</h1><small>${esc(item.merchant_name)} · ${esc(item.code)} · 第 ${esc(item.release_no)} 版</small></div><button data-go="queue">交付队列</button></div>
    <section class="panel pad stack">
      <h2>${latest.revision?'第 '+latest.revision+' 次复核 · '+decisions[data.decision]:'等待首份观察记录'}</h2>
      ${latest.revision?`<small>${sources[data.source]} · ${esc(latest.actor)} · ${time(latest.at)} · 编号 ${esc(data.evidence)}</small>`:''}
      <div class="notice">${latest.minutes==null?'当前不足以判断净节省。演练、核销和无人回复均不能证明自助解决。':'估算每周净节省 '+esc(latest.minutes)+' 分钟。此结果仅用于本期人工复核。'}</div>
      ${latest.payback_weeks!=null?'<p>预计 '+esc(latest.payback_weeks)+' 周收回建档人工时间。此估算不计入经营账。</p>':''}
    </section>
    <form class="stack">
      <section class="panel pad stack"><h2>观察范围</h2>
        <div class="grid">${select('topic','本期主要问题',{use:'日常使用',fit:'实物适配',care:'保养',fault:'故障排查',install:'安装',manual:'查说明书'})}
        ${select('source','资料来源',sources)}
        <label>脱敏观察单编号<input name="evidence" required maxlength="48" pattern="[A-Za-z0-9_\\-]{4,48}" placeholder="仅填编号，不填买家原话"></label>
        ${field('unknown','来源不明的事件数')}</div>
      </section>
      <section class="panel pad stack"><h2>机身主动扫码</h2>
        <div class="grid">${field('opportunities','未提示且能接触贴纸的人数')}${field('found','主动发现人数')}</div>
        <h2>客服带入</h2><p class="muted">同一案例合并复联。未接通与重复追问分别登记。有未接通记录时不推算节省。</p>
        <div class="grid">${field('assisted','独立事件数')}${field('repeated','重复追问事件数')}${field('missed','未接通事件数')}${field('volume','同类每周事件量',false,true)}</div>
      </section>
      <section class="panel pad stack"><h2>自助与交接结果</h2>
        <p class="muted">自助尝试包含放弃。正确停止后交给人工，单独记为交接。空白表示未核实，确认为零请填 0。</p>
        <div class="grid">${field('attempts','可自助尝试',false,true)}${field('independent','独立完成',false,true)}
        ${field('abandoned','中途放弃',false,true)}${field('mistakes','出现误操作的尝试',false,true)}
        ${field('need_handoff','需人工接手',false,true)}${field('handed_over','有效交接',false,true)}
        ${field('unresolved','结果未知',false,true)}</div>
      </section>
      <section class="panel pad stack"><h2>维护工作与服务用时</h2>
        ${field('setup_minutes','首次建档与核实分钟',true,true)}
        <div class="grid">${field('baseline','原流程每件客服分钟',true,true)}${field('current','试点每件客服分钟',true,true)}${field('maintenance','每周新增维护与复核分钟',true,true)}
        ${select('decision','复核决定',decisions)}</div>
        ${tick('comparable','问题、曝光和人群可比')+tick('verified','已核实处理结果，计入复联和交班')+tick('safe','错误动作和放弃未增加')}
        <div class="actions"><button class="primary">保存本次复核</button><button type="button" data-refresh-page>重新核对版本</button></div>
      </section>
    </form>`
  bind(root)
  const form=root.querySelector('form')
  let request=key()
  form.oninput=()=>{request=key()}
  form.elements.topic.onchange=()=>{
    for(const field of form.querySelectorAll('input')){
      if(field.type==='checkbox')field.checked=false
      else field.value=''
    }
    form.elements.decision.value='observe'
    error()
  }
  form.onsubmit=async e=>{
    e.preventDefault()
    const body={...Object.fromEntries(new FormData(form)),event_id,request_key:request,revision:latest.revision}
    for(const field of form.querySelectorAll('[type=number]'))body[field.name]=field.value===''?null:field.valueAsNumber
    for(const field of form.querySelectorAll('[type=checkbox]'))body[field.name]=field.checked
    const button=form.querySelector('.primary')
    button.disabled=true
    error()
    try{
      await api(path,body)
      if(current())await show()
    }catch(e){if(current())error(e)}
    finally{button.disabled=false}
  }
}
window.addEventListener('hashchange',show)
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
api('/session').then(s=>{session=s;show()}).catch(login)
