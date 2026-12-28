// 只展示正式入口与样贴登记。平台复核和厂家签发分别进行。
export async function inspection(ctx, productId) {
  const {root, api, esc, go, key, current, error, item} = ctx
  if (!productId) {
    root.innerHTML = '<div class="panel inspect-empty"><h1>入口巡检</h1><p>请先从交付队列选择一款产品。</p><button class="primary">交付队列</button></div>'
    root.querySelector('button').onclick = () => go('queue')
    return
  }
  const path = '/inspection/' + encodeURIComponent(productId)
  const data = await api(path)
  if (!current()) return
  let busy = false
  const rows = data.rows
  function draw(i) {
    const row = rows[i]
    const edition = data.release_no ? '第 ' + data.release_no + ' 版' : '无在用正式版'
    const title = esc(item?.merchant_name || '') + '　·　' + esc(data.code)
    if (!row) {
      root.innerHTML = '<div class="panel inspect-empty"><h1>入口巡检</h1><b>' + title + '</b><p>暂无已登记入口，请商家核对建档和发布进度。</p><button>交付队列</button></div>'
      root.querySelector('button').onclick = () => go('queue')
      return
    }
    const batch = esc(row.batch_code || '未关联批次')
    const scope = esc(row.entry_code) + '　/　' + batch
    const language = {zh:'中文',en:'英文',de:'德文'}[row.lang] || '语言待核'
    const channel = {STANDARD_DIRECT:'国内直销', AMAZON_PURE_SUPPORT:'仅站内支持'}[row.channel] || '渠道待核'
    const caption = row.status === 'closed' ? '商家已重验，平台已复核。本次记录不能证明批量投放。'
      : row.status === 'ready' ? '商家已重新登记通过。平台核对版本和登记范围，仅结束本次复核。'
      : row.status === 'flagged' ? '已退回商家。请商家负责人从贴纸部署重新验样，登记实扫结果。'
      : !row.available ? '当前范围无法验样或批印。请先核对正式版本、入口和批次。'
      : '如实物与当前登记不符，请退回商家核对入口、版式和批次。'
    const report = {pass:'厂家本人登记实扫通过，未验证批量投放。',waiting:'等待商家实扫。',expired:'复核码已过期，请商家重新开始验样。',fail:'商家登记实扫不符。'}[row.scan] || '暂无匹配的实扫通过记录。'
    const action = row.available && row.status !== 'flagged'
    const ready = row.status === 'ready'
    const state = ['pass','closed'].includes(row.status) ? '样贴已登记' : '禁止批印'
    const line = (title,subtitle,value) => '<div class="row"><div><b>'+title+'</b><small class="muted">'+subtitle+'</small></div><span class="tag">'+value+'</span></div>'
    root.innerHTML = `<div class="inspect stack">
      <div class="title"><h1>入口巡检　/　${esc(row.entry_code)}</h1>
        <div class="actions"><span class="tag">${edition}</span><button data-refresh>刷新巡检</button></div></div>
      ${rows.length > 1 ? '<label class="actions">入口与批次<select aria-label="入口与批次">'+rows.map((r,n) =>
        '<option value="'+n+'" '+(n === i ? 'selected' : '')+'>'+esc(r.entry_code)+' / '+esc(r.batch_code || '未关联')+' · '+esc(r.label)+'</option>').join('')+'</select></label>' : ''}
      <section class="panel">
        <div class="band"><b>${title}</b><small>${channel} · ${language}</small></div>
        ${line('公开内容',row.public?'已按本入口检查当前正式内容，具体款式由买家核对。':'本入口未发布、已停用或依据受限。',row.public?'已校验':'阻断')}
        ${line('客服入口',row.public?'只按本次接待的有效范围读取，发送前再次核对。':'请重新核实入口，不提供具体指导。',row.public?'按范围核实':'停止')}
        ${line('样贴　/　'+batch, report, state)}
        ${line('补件申请','已受理记录独立保留，不根据停发或换版改写。','仅看状态')}
      </section>
      <div class="notice">平台只能复核交付状态，不能代商家授权或发布。<button data-pilot>试点复核</button></div>
      <section class="panel"><div class="band"><b>样贴复核　/　${edition}</b><span class="tag">${esc(row.label)}</span></div>
        <div class="inspect-body stack">
          <div class="inspect-note">${caption}${row.reason ? ' 上次退回原因为'+esc(row.reason)+'。' : ''}</div>
          <small class="muted">${scope} · ${esc(row.size || '尺寸待核')} · ${row.design ? '版式 '+esc(row.design) : '版式待核'} · ${row.checked_at ? '最近登记 '+esc(new Date(row.checked_at).toLocaleString('zh-CN')) : '暂无登记'}</small>
          ${action ? `<div class="actions" data-actions>
            ${ready ? '<button class="primary" data-action="close">本次复核通过</button>' : ''}
            <button data-action="flag">${ready ? '仍不一致，要求重验' : '退回商家核对样贴'}</button></div><div data-check hidden></div>` : ''}
        </div>
      </section>
      <div class="actions"><button data-back>交付队列</button><button data-quality>AI 抽查</button></div>
    </div>`
    const find = s => root.querySelector(s)
    const picker = find('select')
    if (picker) picker.onchange = () => draw(Number(picker.value))
    find('[data-back]').onclick = () => go('queue')
    find('[data-quality]').onclick = () => go('quality',productId)
    find('[data-pilot]').onclick = () => go('pilot',productId)
    find('[data-refresh]').onclick = async () => {
      if (busy) return
      busy = true
      try {
        const next = await api(path)
        if (!current()) return
        Object.assign(data, next)
        rows.splice(0, rows.length, ...next.rows)
        draw(Math.max(0, rows.findIndex(r => r.entry_code === row.entry_code && r.batch_code === row.batch_code)))
      } catch (err) { if (current()) error(err) }
      finally { busy = false }
    }
    root.querySelectorAll('[data-action]').forEach(button => button.onclick = () => {
      if (busy) return
      const close = button.dataset.action === 'close'
      const form = find('[data-check]')
      find('[data-actions]').hidden = true
      form.hidden = false
      form.innerHTML = `<p>${scope} · ${edition}</p>
        ${close ? '<p>确认当前登记与复核范围一致？仅关闭这次异常，不代表厂家签发或实物投放。</p>' :
          '<label>退回原因 <select aria-label="退回原因"><option value="">选择核对项</option><option value="entry">机身码与入口不一致</option><option value="layout">版式与样贴不符</option><option value="version">版本或批次需重验</option></select></label><p>退回将锁定批印，商家须重新实扫。若已贴的码会误导买家，请联系厂家暂停分发。</p>'}
        <div class="actions"><button class="primary" data-submit ${close?'':'disabled'}>${close?'确认结束复核':'确认退回并锁定批印'}</button><button data-cancel>取消</button></div>`
      const submit = find('[data-submit]')
      const reason = form.querySelector('select')
      if (reason) reason.onchange = () => {submit.disabled = !reason.value}
      find('[data-cancel]').onclick = () => draw(i)
      submit.onclick = async () => {
        if (busy || (!close && !reason.value)) return
        busy = true
        root.querySelectorAll('.inspect button, .inspect select').forEach(el => {el.disabled = true})
        try {
          await api(path, {request_key:key(), publication_id:data.publication_id, entry_code:row.entry_code,
            batch_code:row.batch_code, head:row.head, action:close?'close':'flag', reason:close?'verified':reason.value})
          if (!current()) return
          busy = false
          await find('[data-refresh]').onclick()
        } catch (err) {
          if (current()) {
            draw(i)
            error(err)
          }
        } finally {
          busy = false
          if (current() && find('[data-refresh]')) find('[data-refresh]').disabled = false
        }
      }
    })
  }
  draw(0)
}
