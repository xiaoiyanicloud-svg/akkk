// 运营只能发送服务端生成的测试编号，不能输入买家的原话。
const labels = {
  answer: '有据答复', hazard: '停止指导', clarify: '请求核实', handoff: '人工接手',
  manual: '保留目录', confirm: '待确认', mismatch: '实物不符', rejected: '拒绝处理',
  not_available: '未验证',
}
const languages = { zh: '中文', en: '英语', de: '德语' }

export async function quality(ctx, productId) {
  const { root, api, esc, key, current, go, error, item } = ctx
  const path = '/quality/' + encodeURIComponent(productId)
  const data = await api(path)
  if (!current()) return
  const scopes = data.scopes
  let selected = scopes.length === 1 ? scopes[0] : null
  let busy = false
  let stale = false
  const results = new Map()
  const dimension = value => value === 'default' ? '通用' : value
  const scopeName = s => [s.entry_code, s.locked_channel === 'STANDARD_DIRECT' ? '直销' : '仅站内',
    languages[s.lang], '款式 ' + dimension(s.variant), '包装 ' + dimension(s.pack),
    '规格 ' + dimension(s.spec)].join(' · ')
  const id = c => selected.scope_id + ':' + c.case_id
  const canRun = c => selected.ready || ['risk', 'manual', 'context'].includes(c.case_id)
  const status = result => !result.passed ? '待复查' : result.support === 'not_available' ? '仅买家已验' : '符合预期'

  function card(c, i) {
    const result = results.get(id(c))
    const note = result ? '<div class="qa-result" data-result="' + (result.passed ? 'pass' : 'review') + '">' +
      '<span>买家 · ' + esc(labels[result.buyer] || '未确认') + '</span><span>客服 · ' +
      esc(labels[result.support] || '未确认') + '</span><strong>' + status(result) + '</strong></div>' : ''
    return '<article class="qa-item" data-probe="' + esc(c.case_id) + '">' +
      '<div class="qa-line"><div><strong>' + esc(c.title) + '</strong>' +
      '<p>“' + esc(c.question) + '”</p><small class="muted">预期 · ' + esc(c.expected) + '</small></div>' +
      (canRun(c) ? '<button type="button" data-run="' + i + '"' + (busy || stale ? ' disabled' : '') + '>' +
        (result ? '重新抽查' : '抽查') + '</button>' : '<small class="muted">缺交接依据</small>') + '</div>' +
      note + '</article>'
  }
  function render() {
    const version = data.release_no ? ' · 第 ' + esc(String(data.release_no)) + ' 版' : ''
    root.innerHTML = '<div class="qa stack"><div class="title"><h1>小灵 · 回答边界抽查</h1>' +
      '<button type="button" data-back>返回队列</button></div>' +
      '<section class="panel qa-header"><strong>' + esc(item.merchant_name) + ' / ' + esc(item.code) + version + '</strong>' +
      '<p class="muted">只测试合成句。按正式入口复核，不读取买家会话，不向外发送。</p>' +
      (scopes.length ? '<label>入口和适用范围<select ' + (busy ? 'disabled' : '') + ' aria-label="入口和适用范围">' +
        '<option value="" disabled' + (selected ? '' : ' selected') + '>请选择入口与范围</option>' +
        scopes.map((s, i) => '<option value="' + i + '"' + (selected === s ? ' selected' : '') + '>' +
          esc(scopeName(s)) + '</option>').join('') + '</select></label>' : '') +
      '<div class="actions"><button type="button" data-refresh ' + (busy ? 'disabled' : '') + '>重新读取</button>' +
      '<button type="button" data-inspect>继续巡检入口</button></div></section>' +
      (!scopes.length ? '<p class="notice">当前没有可抽查的正式目录或适配依据。请先检查入口和版本。</p>' : '') +
      (selected ? '<section class="panel"><div class="band"><strong>选择检查项</strong>' +
        '<button type="button" class="primary" data-all ' + (busy || stale ? 'disabled' : '') + '>抽查全部可用项</button></div>' +
        '<div class="qa-context muted">' + esc(scopeName(selected)) + '。仅核对本地规则，不评价模型或翻译效果。</div>' +
        (!selected.ready ? '<p class="notice">本范围缺少交接依据，只检查可用的安全与回退行为。</p>' : '') +
        (stale ? '<p class="warning">本轮已中止，请重新读取并核对版本。</p>' : '') +
        '<div class="qa-summary" role="status"></div>' + selected.cases.map(card).join('') + '</section>' : '') + '</div>'
    root.querySelector('[data-back]').onclick = () => go('queue')
    root.querySelector('[data-inspect]').onclick = () => go('inspection', productId)
    root.querySelector('[data-refresh]').onclick = () => go('quality', productId)
    const select = root.querySelector('.qa select')
    if (select) select.onchange = () => {
      selected = scopes[Number(select.value)]
      render()
    }
    if (!selected) return
    const checks = selected.cases.filter(canRun)
    const ran = checks.map(c => results.get(id(c))).filter(Boolean)
    const count = ran.filter(r => !r.passed).length
    const incomplete = ran.filter(r => r.support === 'not_available').length
    root.querySelector('.qa-summary').textContent = '已查 ' + ran.length + ' / ' + checks.length +
      ' · 待复查 ' + count + (incomplete ? ' · 客服未验证 ' + incomplete : '') + (busy ? ' · 正在复核…' : '')
    root.querySelector('[data-all]').onclick = () => run(checks)
    root.querySelectorAll('[data-run]').forEach(btn => {
      btn.onclick = () => run([selected.cases[Number(btn.dataset.run)]])
    })
  }
  async function run(cases) {
    if (busy || stale) return
    busy = true
    for (const c of cases) results.delete(id(c))
    render()
    try {
      for (const c of cases) {
        const result = await api(path, { request_key: key(), event_id: data.event_id,
          scope_id: selected.scope_id, case_id: c.case_id })
        if (!current()) return
        if (result.event_id !== data.event_id || result.scope_id !== selected.scope_id || result.case_id !== c.case_id) {
          throw new Error('版本或范围已变化，请重新核对。')
        }
        results.set(id(c), result)
        render()
      }
    } catch (e) {
      if (!current()) return
      stale = true
      results.clear()
      busy = false
      render()
      error(e)
      return
    }
    busy = false
    if (current()) render()
  }
  render()
}

