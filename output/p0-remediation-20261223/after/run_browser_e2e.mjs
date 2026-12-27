import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'

const require = createRequire(import.meta.url)
const pwPath = path.join(process.env.TEMP, 'akkk-guide-browser', 'node_modules', 'playwright-core')
const { chromium } = require(pwPath)

const API = 'http://127.0.0.1:8011'
const FRONTEND = 'http://127.0.0.1:5183'
const ADMIN = 'http://127.0.0.1:5184'
const OUT_DIR = path.resolve(process.cwd(), 'output', 'p0-remediation-20261223')
const SHOT_DIR = path.join(OUT_DIR, 'screenshots')
fs.mkdirSync(SHOT_DIR, { recursive: true })

async function apiJson(url, opts = {}) {
  const res = await fetch(url, opts)
  const text = await res.text()
  let data = null
  try { data = JSON.parse(text) } catch { data = text }
  if (!res.ok) throw new Error(`${opts.method || 'GET'} ${url} -> ${res.status}: ${text}`)
  return data
}

async function seedProductsViaApi() {
  const login = await apiJson(`${API}/api/merchant/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: 'purespring_boss', password: 'akkk2026' }),
  })
  const auth = { Authorization: `Bearer ${login.access_token}`, 'Content-Type': 'application/json' }

  // 1) Create QA600 (will be published through REAL interactive trial UI in browser!)
  const p600 = await apiJson(`${API}/api/v1/merchant/products`, {
    method: 'POST',
    headers: auth,
    body: JSON.stringify({
      model_code: 'QA600-E2E',
      name_i18n: { zh: 'QA600 新版测试机', en: 'QA600 V1 Test' },
      brand_name_i18n: { zh: '净泉', en: 'PureSpring' },
      short_code: 'qa600-e2e',
      template_type: 'water_v1',
      region_profile: 'cn',
    }),
  })
  const pid600 = p600.product_id
  await apiJson(`${API}/api/v1/merchant/products/${pid600}/changes`, {
    method: 'POST',
    headers: auth,
    body: JSON.stringify({
      request_key: 'e2e_chg_600',
      operations: [
        {
          item_id: 'e600_step1',
          item_kind: 'step',
          expected_rev: 0,
          payload: { title: '连接进水管', instruction: '插紧进水快接直到听到咔哒声', expected_result: '接头无松动' },
          evidence: [{ field_code: 'ROOT', source_role: 'manufacturer_reply', originator: '王工', statement: '确认步骤' }],
        },
        {
          item_id: 'e600_exit',
          item_kind: 'service',
          expected_rev: 0,
          payload: { title: '联系官方客服', message: '请发送摘要至原购买平台客服处理。' },
          evidence: [{ field_code: 'ROOT', source_role: 'manufacturer_reply', originator: '赵主管', statement: '客服出口' }],
        },
        {
          item_id: 'e600_task',
          item_kind: 'task',
          expected_rev: 0,
          payload: { title: '首次安装指引', goal: '完成初次通水检查', scene: 'install' },
          refs: [
            { slot: 'steps', target_id: 'e600_step1', role: 'dependency', position: 0 },
            { slot: 'failure_exit', target_id: 'e600_exit', role: 'navigation', position: 0 },
          ],
          evidence: [{ field_code: 'ROOT', source_role: 'manufacturer_reply', originator: '王工', statement: '安装任务' }],
        },
      ],
    }),
  }).then(async (chg) => {
    const ev = Object.fromEntries(chg.applied.map((a) => [a.item_id, a.evidence_ids]))
    await apiJson(`${API}/api/v1/merchant/products/${pid600}/decisions`, {
      method: 'POST',
      headers: auth,
      body: JSON.stringify({
        request_key: 'e2e_dec_600',
        decisions: [
          { item_id: 'e600_step1', rev: 1, duty: 'tech', action: 'approve', business_person: '王工', evidence_set: ev.e600_step1 },
          { item_id: 'e600_exit', rev: 1, duty: 'after_sales', action: 'approve', business_person: '赵主管', evidence_set: ev.e600_exit },
          { item_id: 'e600_task', rev: 1, duty: 'tech', action: 'approve', business_person: '王工', evidence_set: ev.e600_task },
          { item_id: 'e600_task', rev: 1, duty: 'ops', action: 'approve', business_person: '陈运营', evidence_set: [] },
        ],
      }),
    })
  })
  // Build candidate (untried yet!) so browser admin performs the REAL interactive trial & publishes!
  await apiJson(`${API}/api/v1/merchant/products/${pid600}/candidates`, {
    method: 'POST',
    headers: auth,
    body: JSON.stringify({
      request_key: 'e2e_cand_600',
      selected_items: [{ item_id: 'e600_task', rev: 1 }],
      audience_keys: ['STANDARD_DIRECT|zh|default|default|default'],
    }),
  })

  // 2) Create QA700 dual-channel product with internal_note secret + external link on exit
  const p700 = await apiJson(`${API}/api/v1/merchant/products`, {
    method: 'POST',
    headers: auth,
    body: JSON.stringify({
      model_code: 'QA700-DUAL',
      name_i18n: { zh: 'QA700 双渠道机', en: 'QA700 Dual' },
      brand_name_i18n: { zh: '净泉', en: 'PureSpring' },
      short_code: 'qa700-dual',
      template_type: 'water_v1',
      region_profile: 'cn',
    }),
  })
  const pid700 = p700.product_id
  await apiJson(`${API}/api/v1/merchant/products/${pid700}/entries`, {
    method: 'POST', headers: auth, body: JSON.stringify({ token_key: 'qa700-amz-e2e', channel_limit: 'AMAZON_PURE_SUPPORT' }),
  })
  await apiJson(`${API}/api/v1/merchant/products/${pid700}/entries`, {
    method: 'POST', headers: auth, body: JSON.stringify({ token_key: 'qa700-dir-e2e', channel_limit: 'STANDARD_DIRECT' }),
  })
  const chg700 = await apiJson(`${API}/api/v1/merchant/products/${pid700}/changes`, {
    method: 'POST',
    headers: auth,
    body: JSON.stringify({
      request_key: 'e2e_chg_700',
      operations: [
        {
          item_id: 'e700_step_a', item_kind: 'step', expected_rev: 0,
          payload: { title: '复位操作', instruction: '长按电源键 3 秒', internal_note: 'BROWSER_SECRET_NEVER_SEND' },
          evidence: [{ field_code: 'ROOT', source_role: 'manufacturer_reply', originator: '王工', statement: '确认' }],
        },
        {
          item_id: 'e700_step_b', item_kind: 'step', expected_rev: 0,
          payload: { title: '独立保养步骤', instruction: '擦拭外壳传感器' },
          evidence: [{ field_code: 'ROOT', source_role: 'manufacturer_reply', originator: '王工', statement: '确认' }],
        },
        {
          item_id: 'e700_exit', item_kind: 'service', expected_rev: 0,
          payload: { title: 'Support Contact', message: 'Contact via Amazon order messages. https://bad.example.com' },
          evidence: [{ field_code: 'ROOT', source_role: 'manufacturer_reply', originator: '赵主管', statement: '确认' }],
        },
        {
          item_id: 'e700_task_a', item_kind: 'task', expected_rev: 0,
          payload: { title: 'Reset Troubleshooting', goal: 'Clear indicator error', scene: 'fault' },
          refs: [
            { slot: 'steps', target_id: 'e700_step_a', role: 'dependency', position: 0 },
            { slot: 'failure_exit', target_id: 'e700_exit', role: 'navigation', position: 0 },
          ],
          evidence: [{ field_code: 'ROOT', source_role: 'manufacturer_reply', originator: '王工', statement: '确认' }],
        },
        {
          item_id: 'e700_task_b', item_kind: 'task', expected_rev: 0,
          payload: { title: 'Independent Maintenance', goal: 'Clean sensor panel', scene: 'operation' },
          refs: [
            { slot: 'steps', target_id: 'e700_step_b', role: 'dependency', position: 0 },
            { slot: 'failure_exit', target_id: 'e700_exit', role: 'navigation', position: 0 },
          ],
          evidence: [{ field_code: 'ROOT', source_role: 'manufacturer_reply', originator: '王工', statement: '确认' }],
        },
      ],
    }),
  })
  const ev7 = Object.fromEntries(chg700.applied.map((a) => [a.item_id, a.evidence_ids]))
  await apiJson(`${API}/api/v1/merchant/products/${pid700}/decisions`, {
    method: 'POST', headers: auth,
    body: JSON.stringify({
      request_key: 'e2e_dec_700',
      decisions: [
        { item_id: 'e700_step_a', rev: 1, duty: 'tech', action: 'approve', business_person: '王工', evidence_set: ev7.e700_step_a },
        { item_id: 'e700_step_b', rev: 1, duty: 'tech', action: 'approve', business_person: '王工', evidence_set: ev7.e700_step_b },
        { item_id: 'e700_exit', rev: 1, duty: 'after_sales', action: 'approve', business_person: '赵主管', evidence_set: ev7.e700_exit },
        { item_id: 'e700_task_a', rev: 1, duty: 'tech', action: 'approve', business_person: '王工', evidence_set: ev7.e700_task_a },
        { item_id: 'e700_task_a', rev: 1, duty: 'ops', action: 'approve', business_person: '陈运营', evidence_set: [] },
        { item_id: 'e700_task_b', rev: 1, duty: 'tech', action: 'approve', business_person: '王工', evidence_set: ev7.e700_task_b },
        { item_id: 'e700_task_b', rev: 1, duty: 'ops', action: 'approve', business_person: '陈运营', evidence_set: [] },
      ],
    }),
  })
  const cand700 = (await apiJson(`${API}/api/v1/merchant/products/${pid700}/candidates`, {
    method: 'POST', headers: auth,
    body: JSON.stringify({
      request_key: 'e2e_cand_700',
      selected_items: [{ item_id: 'e700_task_a', rev: 1 }, { item_id: 'e700_task_b', rev: 1 }],
      audience_keys: ['STANDARD_DIRECT|zh|A|default|default', 'AMAZON_PURE_SUPPORT|en|B|default|default'],
    }),
  })).snapshot
  for (let i = 0; i < cand700.scope_plan.required_trials.length; i++) {
    const rc = cand700.scope_plan.required_trials[i]
    const obs = { trial_mode: 'private_interactive', terminal_state: rc.expected_terminal }
    if (rc.path_kind === 'success') { obs.visited_steps = rc.required_step_ids; obs.safety_acknowledged = true; obs.result_choice = 'completed' }
    if (rc.path_kind === 'handoff') { obs.visited_steps = rc.required_step_ids.slice(0, 1); obs.handoff_checked = true; obs.external_links_count = 0 }
    await apiJson(`${API}/api/v1/merchant/products/${pid700}/candidates/${cand700.snapshot_id}/checks`, {
      method: 'POST', headers: auth,
      body: JSON.stringify({ request_key: `e7_chk_${i}`, manifest_digest: cand700.manifest_digest, audience_key: rc.audience_key, case_key: rc.case_key, executor_kind: 'human_trial', result: 'pass', observed: obs }),
    })
  }
  await apiJson(`${API}/api/v1/merchant/products/${pid700}/publications`, {
    method: 'POST', headers: auth,
    body: JSON.stringify({ request_key: 'e2e_pub_700', snapshot_id: cand700.snapshot_id, manifest_digest: cand700.manifest_digest, authorized_name: '老板', agreed: true }),
  })
  return { pid600, pid700, auth }
}

async function main() {
  const { pid600, pid700, auth } = await seedProductsViaApi()
  const results = { checks: {}, network_captures: {} }
  const browser = await chromium.launch({ channel: 'chrome', headless: true })

  try {
    // --- 1. ADMIN 900px: REAL interactive trial & publish QA600 ---
    const adminCtx = await browser.newContext({ viewport: { width: 900, height: 820 } })
    const adminPage = await adminCtx.newPage()
    await adminPage.goto(`${ADMIN}/login`)
    await adminPage.fill('input[type="text"], input[name="username"], input[placeholder*="账号"]', 'purespring_boss')
    await adminPage.fill('input[type="password"]', 'akkk2026')
    await adminPage.click('button[type="submit"], button:has-text("登录")')
    await adminPage.waitForURL((u) => !u.pathname.includes('/login'), { timeout: 10000 })
    await adminPage.goto(`${ADMIN}/guides`)
    await adminPage.waitForSelector('select', { timeout: 10000 })
    await adminPage.selectOption('select', pid600)
    await adminPage.waitForTimeout(400)
    results.checks.admin_900_overflow = await adminPage.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)

    await adminPage.click('button:has-text("发布中心")')
    await adminPage.waitForSelector('button:has-text("打开试走与授权")', { timeout: 10000 })
    await adminPage.click('button:has-text("打开试走与授权")')
    await adminPage.waitForSelector('button:has-text("开始实操试走")', { timeout: 10000 })
    await adminPage.screenshot({ path: path.join(SHOT_DIR, 'admin-900-release-before-trial.png'), fullPage: false })

    // Run REAL interactive success walkthrough
    await adminPage.locator('button:has-text("开始实操试走")').first().click()
    await adminPage.waitForSelector('text=连接进水管', { timeout: 6000 })
    await adminPage.screenshot({ path: path.join(SHOT_DIR, 'admin-900-trial-runner.png'), fullPage: false })
    await adminPage.click('button:has-text("核对实际结果")')
    await adminPage.click('button:has-text("已恢复 / 已确认完成")')
    await adminPage.waitForSelector('text=1 / 2 通过', { timeout: 8000 })

    // Run REAL interactive handoff walkthrough (the remaining button labeled "开始实操试走")
    await adminPage.locator('.trial-row button:text-is("开始实操试走")').first().click()
    await adminPage.waitForSelector('button:has-text("打开人工交接视图")', { timeout: 6000 })
    await adminPage.click('button:has-text("打开人工交接视图")')
    await adminPage.locator('.ack-row input[type="checkbox"]').last().check()
    await adminPage.click('button:has-text("确认通过交接试走")')
    await adminPage.waitForSelector('text=2 / 2 通过', { timeout: 8000 })

    // Authorize & Publish QA600
    await adminPage.fill('input[placeholder*="真实授权人姓名"]', '王总')
    await adminPage.locator('.agree-row input[type="checkbox"]').check()
    await adminPage.click('button:has-text("正式授权发布")')
    await adminPage.waitForSelector('text=已发布 · 第 1 版', { timeout: 8000 })
    await adminPage.click('button[aria-label="关闭发布中心"]')
    await adminPage.waitForTimeout(500)
    await adminPage.screenshot({ path: path.join(SHOT_DIR, 'admin-900-guide-home-consistent.png'), fullPage: false })
    results.checks.admin_home_shows_v1_published = await adminPage.locator('text=已发布 · 第 1 版').first().isVisible()

    // Check 600px half-screen overflow
    await adminPage.setViewportSize({ width: 600, height: 820 })
    await adminPage.waitForTimeout(300)
    await adminPage.click('button:has-text("发布中心")')
    await adminPage.waitForTimeout(400)
    results.checks.admin_600_overflow = await adminPage.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)
    await adminPage.screenshot({ path: path.join(SHOT_DIR, 'admin-600-release-halfscreen.png'), fullPage: false })
    await adminCtx.close()

    // --- 2. CONSUMER 390px: R01 scan new V1-only product QA600 ---
    const h5Ctx = await browser.newContext({ viewport: { width: 390, height: 844 } })
    const h5Page = await h5Ctx.newPage()
    await h5Page.goto(`${FRONTEND}/s/${pid600}`)
    await h5Page.waitForSelector('text=首次安装指引', { timeout: 10000 })
    results.checks.r01_consumer_qa600_url = h5Page.url()
    results.checks.r01_h5_390_overflow = await h5Page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)
    await h5Page.screenshot({ path: path.join(SHOT_DIR, 'h5-390-r01-qa600-tasks.png'), fullPage: false })

    // Complete task explicitly -> writes valid INSTALL_DONE event
    await h5Page.click('button:has-text("首次安装指引")')
    await h5Page.waitForSelector('text=连接进水管', { timeout: 6000 })
    await h5Page.click('button:has-text("核对实际结果")')
    await h5Page.click('button:has-text("已恢复 / 已确认完成")')
    await h5Page.waitForSelector('text=已记录你自报的完成结果', { timeout: 6000 })

    // --- 3. CONSUMER 390px: R04 Amazon channel isolation + capture RAW HTTP response ---
    let rawAmz = null
    h5Page.on('response', async (resp) => {
      if (resp.url().includes(`/api/h5/models/${pid700}/published`)) {
        rawAmz = {
          url: resp.url(),
          status: resp.status(),
          cache_control: resp.headers()['cache-control'] || null,
          body: await resp.text(),
        }
      }
    })
    await h5Page.goto(`${FRONTEND}/s/${pid700}/tasks?entry=qa700-amz-e2e`)
    await h5Page.waitForSelector('text=Reset Troubleshooting', { timeout: 10000 })
    results.network_captures.r04_amazon_published = rawAmz
    results.checks.r04_no_secret = rawAmz ? !rawAmz.body.includes('BROWSER_SECRET_NEVER_SEND') : false
    results.checks.r04_no_other_channel = rawAmz ? !rawAmz.body.includes('STANDARD_DIRECT') : false
    results.checks.r04_no_external_url = rawAmz ? !rawAmz.body.includes('https://') && !rawAmz.body.includes('http://') : false
    results.checks.r04_no_store_header = rawAmz ? rawAmz.cache_control === 'no-store' : false
    results.checks.r04_no_channel_switcher_ui = (await h5Page.locator('text=切换适用版本').count()) === 0
    await h5Page.screenshot({ path: path.join(SHOT_DIR, 'h5-390-r04-qa700-amazon.png'), fullPage: false })

    // --- 4. R10: Withdraw e700_step_a tech approval -> task disappears immediately, task B remains ---
    await apiJson(`${API}/api/v1/merchant/products/${pid700}/decisions`, {
      method: 'POST', headers: auth,
      body: JSON.stringify({
        request_key: 'e2e_wd_700a',
        decisions: [{ item_id: 'e700_step_a', rev: 1, duty: 'tech', action: 'withdraw', business_person: '王工', reason: 'E2E撤回验证', evidence_set: [] }],
      }),
    })
    await h5Page.reload()
    await h5Page.waitForSelector('text=Independent Maintenance', { timeout: 10000 })
    results.checks.r10_withdrawn_task_hidden = (await h5Page.locator('text=Reset Troubleshooting').count()) === 0
    results.checks.r10_independent_task_kept = (await h5Page.locator('text=Independent Maintenance').count()) === 1
    await h5Page.screenshot({ path: path.join(SHOT_DIR, 'h5-390-r10-after-withdraw.png'), fullPage: false })

    // --- 5. R03: Suspend QA600 -> consumer immediately blocked (423) ---
    const pubs = await apiJson(`${API}/api/v1/merchant/products/${pid600}/publications`, { headers: auth })
    await apiJson(`${API}/api/v1/merchant/products/${pid600}/suspensions`, {
      method: 'POST', headers: auth,
      body: JSON.stringify({ request_key: 'e2e_sus_600', expected_event_id: pubs.state_event_id, reason: 'E2E紧急暂停' }),
    })
    await h5Page.goto(`${FRONTEND}/s/${pid600}/tasks`)
    await h5Page.waitForSelector('text=该产品指南已暂停分发', { timeout: 10000 })
    results.checks.r03_suspended_ui_shown = await h5Page.locator('text=该产品指南已暂停分发').first().isVisible()
    await h5Page.screenshot({ path: path.join(SHOT_DIR, 'h5-390-r03-qa600-suspended.png'), fullPage: false })

    await h5Ctx.close()
  } finally {
    await browser.close()
  }

  fs.writeFileSync(path.join(OUT_DIR, 'after', 'browser_e2e_results.json'), JSON.stringify(results, null, 2), 'utf-8')
  console.log(JSON.stringify(results.checks, null, 2))
}

main().catch((err) => {
  console.error(err)
  process.exit(1)
})
