import { createRequire } from 'node:module'
import fs from 'node:fs'
import path from 'node:path'

const require = createRequire(import.meta.url)
const { chromium } = require(path.join(process.env.TEMP, 'akkk-guide-browser/node_modules/playwright-core'))

const OUT_DIR = path.resolve('d:/akkk/output/p0-remediation-r2-20261224')
const SHOTS = path.join(OUT_DIR, 'screenshots')
const META = JSON.parse(fs.readFileSync(path.join(OUT_DIR, 'after/e2e_seed_meta.json'), 'utf8'))

const BE = 'http://127.0.0.1:8012'
const FE = 'http://127.0.0.1:5185'
const AD = 'http://127.0.0.1:5186'

async function hasHorizontalOverflow(page) {
  return await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1)
}

async function getAuthHeader(merchantCtx) {
  const lr = await merchantCtx.request.post(`${BE}/api/merchant/login`, {
    data: { username: 'purespring_boss', password: 'akkk2026' },
  })
  const lj = await lr.json()
  return { Authorization: `Bearer ${lj.access_token}` }
}

async function main() {
  const results = { checks: {}, overflows: {} }
  const browser = await chromium.launch({ channel: 'chrome', headless: true })

  // TWO completely isolated browser contexts: merchant & consumer
  const merchantCtx = await browser.newContext({ viewport: { width: 900, height: 820 } })
  const buyerCtx = await browser.newContext({ viewport: { width: 390, height: 844 } })

  const mPage = await merchantCtx.newPage()
  const bPage = await buyerCtx.newPage()

  // 1) Merchant login in merchantCtx
  await mPage.goto(`${AD}/login`, { waitUntil: 'networkidle' })
  await mPage.locator('input[type="text"], input:not([type])').first().fill('purespring_boss')
  await mPage.locator('input[type="password"]').first().fill('akkk2026')
  await mPage.locator('button[type="submit"], button:has-text("登录")').first().click()
  await mPage.waitForURL((u) => !u.pathname.includes('/login'), { timeout: 10000 })
  await mPage.waitForTimeout(600)
  const authHdr = await getAuthHeader(merchantCtx)

  // 2) P0-R2: Direct vs Amazon real media byte fetch check
  const mDirect = await buyerCtx.request.get(`${BE}/api/h5/models/${META.r2med.product_id}/media/${META.r2med.media_id}?entry=${META.r2med.direct_entry}&variant=vA`)
  const mAmz = await buyerCtx.request.get(`${BE}/api/h5/models/${META.r2med.product_id}/media/${META.r2med.media_id}?entry=${META.r2med.amazon_entry}&variant=vB`)
  const mBadVar = await buyerCtx.request.get(`${BE}/api/h5/models/${META.r2med.product_id}/media/${META.r2med.media_id}?entry=${META.r2med.direct_entry}&variant=vB`)
  results.checks.P0_R2_media = {
    direct_status: mDirect.status(),
    direct_bytes: (await mDirect.body()).length,
    amazon_status: mAmz.status(),
    wrong_variant_status: mBadVar.status(),
    passed: mDirect.status() === 200 && (await mDirect.body()).length === META.r2med.media_bytes && mAmz.status() === 403 && mBadVar.status() === 403,
  }

  // 3) P0-R4: Multi-pack disambiguation at 320px/390px/430px
  await bPage.goto(`${FE}/s/${META.r2pack.product_id}/tasks?variant=A`, { waitUntil: 'networkidle' })
  await bPage.waitForTimeout(400)
  const packText = await bPage.innerText('body')
  const hasPickerPrompt = packText.includes('出厂包装')
  const noRawSlice = !packText.includes('STANDARD_DIRECT|zh|A|')
  await bPage.screenshot({ path: path.join(SHOTS, 'h5-390-p0r4-pack-picker.png'), fullPage: true })
  for (const w of [320, 390, 430]) {
    await bPage.setViewportSize({ width: w, height: 844 })
    await bPage.waitForTimeout(150)
    results.overflows[`h5_${w}_pack`] = await hasHorizontalOverflow(bPage)
  }
  await bPage.setViewportSize({ width: 390, height: 844 })
  await bPage.getByRole('button', { name: /small/i }).click()
  await bPage.waitForTimeout(500)
  const afterSmallText = await bPage.innerText('body')
  results.checks.P0_R4_pack = {
    hasPickerPrompt,
    noRawSlice,
    narrowed_to_small: afterSmallText.includes('标准小包装安装') && !afterSmallText.includes('家庭大包装安装'),
    passed: hasPickerPrompt && noRawSlice && afterSmallText.includes('标准小包装安装'),
  }

  // 4) P0-R6a: Amazon entry completion reports 201 and displays honest server-recorded copy
  let evStatus = null
  const onResp = (res) => {
    if (res.url().includes('/api/h5/events') && res.request().method() === 'POST') evStatus = res.status()
  }
  bPage.on('response', onResp)
  await bPage.goto(`${FE}/s/${META.r2med.product_id}/tasks?entry=${META.r2med.amazon_entry}&variant=vB`, { waitUntil: 'networkidle' })
  await bPage.getByRole('button', { name: /Amazon Setup Guide/ }).click()
  await bPage.waitForTimeout(300)
  await bPage.getByRole('button', { name: '下一步' }).click()
  await bPage.waitForTimeout(300)
  await bPage.getByRole('button', { name: '核对实际结果' }).click()
  await bPage.waitForTimeout(300)
  await bPage.getByRole('button', { name: /已恢复 \/ 已确认完成/ }).click()
  await bPage.waitForTimeout(700)
  const amzDoneText = await bPage.innerText('body')
  await bPage.screenshot({ path: path.join(SHOTS, 'h5-390-p0r6-amazon-recorded.png'), fullPage: true })
  bPage.off('response', onResp)
  results.checks.P0_R6_amazon_event = {
    event_http_status: evStatus,
    honest_ui_text: amzDoneText.includes('服务器已记录'),
    zero_external_links: (await bPage.locator('a[href^="http"]').count()) === 0,
    passed: evStatus === 201 && amzDoneText.includes('服务器已记录'),
  }

  // 5) P0-R6b: Failed submit honesty check (500 on POST /api/h5/events -> NEVER shows "服务器已记录"!)
  await bPage.route('**/api/h5/events', (route) => {
    route.fulfill({ status: 500, contentType: 'application/json', body: JSON.stringify({ detail: '模拟服务器故障' }) })
  })
  await bPage.goto(`${FE}/s/${META.r2med.product_id}/tasks?entry=${META.r2med.amazon_entry}&variant=vB`, { waitUntil: 'networkidle' })
  await bPage.getByRole('button', { name: /Amazon Setup Guide/ }).click()
  await bPage.waitForTimeout(250)
  await bPage.getByRole('button', { name: '下一步' }).click()
  await bPage.waitForTimeout(250)
  await bPage.getByRole('button', { name: '核对实际结果' }).click()
  await bPage.waitForTimeout(250)
  await bPage.getByRole('button', { name: /已恢复 \/ 已确认完成/ }).click()
  await bPage.waitForTimeout(700)
  const failDoneText = await bPage.innerText('body')
  await bPage.screenshot({ path: path.join(SHOTS, 'h5-390-p0r6-submit-failed-honest.png'), fullPage: true })
  await bPage.unroute('**/api/h5/events')
  results.checks.P0_R6_failed_submit_honest = {
    never_claims_recorded: !failDoneText.includes('服务器已记录'),
    shows_honest_failure: failDoneText.includes('暂未成功记录') || failDoneText.includes('提交未生效'),
    has_retry_button: failDoneText.includes('重试提交'),
    passed: !failDoneText.includes('服务器已记录') && (failDoneText.includes('暂未成功记录') || failDoneText.includes('提交未生效')),
  }

  // 6) P0-R1a: Offline guard — buyer goes offline on step 1 -> clicking Next blocks step 2 & shows retry notice
  await bPage.goto(`${FE}/s/ro600/tasks`, { waitUntil: 'networkidle' })
  await bPage.getByRole('button', { name: /净水器滤芯安装/ }).click()
  await bPage.waitForTimeout(400)
  await buyerCtx.setOffline(true)
  await bPage.getByRole('button', { name: '下一步' }).click()
  await bPage.waitForTimeout(600)
  const offlineText = await bPage.innerText('body')
  await buyerCtx.setOffline(false)
  results.checks.P0_R1_offline_guard = {
    blocked_step2_offline: !offlineText.includes('第2步'),
    shows_retry_notice: offlineText.includes('网络') || offlineText.includes('重试') || offlineText.includes('不可用'),
    passed: !offlineText.includes('第2步') && (offlineText.includes('网络') || offlineText.includes('重试') || offlineText.includes('不可用')),
  }

  // 7) P0-R1b: Buyer on RO-600G step 1 -> Merchant suspends in SEPARATE context -> Buyer clicks Next WITHOUT reload!
  await bPage.goto(`${FE}/s/ro600/tasks`, { waitUntil: 'networkidle' })
  await bPage.getByRole('button', { name: /净水器滤芯安装/ }).click()
  await bPage.waitForTimeout(400)
  const step1Visible = (await bPage.innerText('body')).includes('第1步')
  await bPage.screenshot({ path: path.join(SHOTS, 'h5-390-p0r1-before-suspend.png'), fullPage: true })
  const susRes = await merchantCtx.request.post(`${BE}/api/v1/merchant/products/ro600/suspensions`, {
    headers: authHdr,
    data: { request_key: `e2e_sus_${Date.now()}`, expected_event_id: META.ro600.event_id, reason: '现场双上下文紧急暂停测试' },
  })
  const susStatus = susRes.status()
  await bPage.getByRole('button', { name: '下一步' }).click()
  await bPage.waitForTimeout(600)
  const afterPauseText = await bPage.innerText('body')
  await bPage.screenshot({ path: path.join(SHOTS, 'h5-390-p0r1-after-suspend-noreload.png'), fullPage: true })
  results.checks.P0_R1_foreground_pause = {
    step1Visible,
    suspend_http_status: susStatus,
    blocked_without_reload: afterPauseText.includes('已暂停分发'),
    step2_NOT_shown: !afterPauseText.includes('第2步'),
    passed: step1Visible && susStatus === 200 && afterPauseText.includes('已暂停分发') && !afterPauseText.includes('第2步'),
  }

  // 8) P0-R1c: Foreground step-2 approval withdrawal without reload!
  await bPage.goto(`${FE}/s/${META.r2wd.product_id}/tasks`, { waitUntil: 'networkidle' })
  await bPage.getByRole('button', { name: /双步撤回测试任务/ }).click()
  await bPage.waitForTimeout(400)
  const wdStep1Ok = (await bPage.innerText('body')).includes('第1步')
  const wdRes = await merchantCtx.request.post(`${BE}/api/v1/merchant/products/${META.r2wd.product_id}/decisions`, {
    headers: authHdr,
    data: {
      request_key: `e2e_wd_s2_${Date.now()}`,
      decisions: [{
        item_id: META.r2wd.step2_id,
        rev: 1,
        field_code: 'ROOT',
        member_key: '',
        duty: 'tech',
        action: 'withdraw',
        business_person: '总工张',
        evidence_set: META.r2wd.step2_ev_ids,
        reason: '双上下文撤回测试',
      }],
    },
  })
  const wdStatus = wdRes.status()
  await bPage.getByRole('button', { name: '下一步' }).click()
  await bPage.waitForTimeout(600)
  const afterWdText = await bPage.innerText('body')
  await bPage.screenshot({ path: path.join(SHOTS, 'h5-390-p0r1-after-withdraw-noreload.png'), fullPage: true })
  results.checks.P0_R1_foreground_withdraw = {
    wdStep1Ok,
    withdraw_http_status: wdStatus,
    step2_NOT_shown: !afterWdText.includes('第2步'),
    blocked_notice: afterWdText.includes('重新确认') || afterWdText.includes('撤回') || afterWdText.includes('停止'),
    passed: wdStep1Ok && wdStatus === 200 && !afterWdText.includes('第2步') && (afterWdText.includes('重新确认') || afterWdText.includes('撤回') || afterWdText.includes('停止')),
  }

  // 9) P0-R5: Real Admin Trial Runner UI shows REAL varA & varB options (zero hardcoded placeholders!)
  await mPage.goto(`${AD}/guides`, { waitUntil: 'networkidle' })
  await mPage.waitForSelector('select', { timeout: 10000 })
  await mPage.selectOption('select', META.r2trial.product_id)
  await mPage.waitForTimeout(400)
  await mPage.click('button:has-text("发布中心")')
  await mPage.waitForSelector('button:has-text("打开试走与授权")', { timeout: 10000 })
  await mPage.click('button:has-text("打开试走与授权")')
  await mPage.waitForSelector('.trial-row:has-text("未知款式") button', { timeout: 10000 })
  await mPage.locator('.trial-row:has-text("未知款式") button').first().click()
  await mPage.waitForSelector('.shared-task-shell button:has-text("varB")', { timeout: 10000 })
  const runnerText = await mPage.locator('.shared-task-shell').innerText()
  await mPage.screenshot({ path: path.join(SHOTS, 'admin-900-p0r5-real-trial-runner.png'), fullPage: false })
  results.checks.P0_R5_admin_real_trial = {
    shows_real_varA: runnerText.includes('varA'),
    shows_real_varB: runnerText.includes('varB'),
    no_hardcoded_placeholder: !runnerText.includes('已核准款式选项（仅展示辨识特征）'),
    passed: runnerText.includes('varA') && runnerText.includes('varB') && !runnerText.includes('已核准款式选项（仅展示辨识特征）'),
  }
  await mPage.click('button[aria-label="关闭发布中心"]')
  await mPage.waitForTimeout(300)

  // 10) Admin half-screen 600px & 900px overflow checks
  for (const w of [600, 900]) {
    await mPage.setViewportSize({ width: w, height: 820 })
    await mPage.waitForTimeout(300)
    results.overflows[`admin_${w}`] = await hasHorizontalOverflow(mPage)
  }
  await mPage.setViewportSize({ width: 900, height: 820 })
  await mPage.screenshot({ path: path.join(SHOTS, 'admin-900-r2-home.png'), fullPage: false })
  await mPage.setViewportSize({ width: 600, height: 820 })
  await mPage.screenshot({ path: path.join(SHOTS, 'admin-600-r2-halfscreen.png'), fullPage: false })

  await browser.close()
  fs.writeFileSync(path.join(OUT_DIR, 'after/browser_e2e_r2_results.json'), JSON.stringify(results, null, 2))
  console.log(JSON.stringify(results, null, 2))
  const allPassed = Object.values(results.checks).every((c) => c.passed)
  const anyOverflow = Object.values(results.overflows).some(Boolean)
  if (!allPassed || anyOverflow) process.exit(1)
}

main().catch((err) => {
  console.error(err)
  process.exit(1)
})
