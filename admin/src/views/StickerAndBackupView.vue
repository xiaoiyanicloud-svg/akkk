<template>
  <div class="space-y-5 max-w-5xl">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold text-zinc-900 tracking-tight">印刷热敏贴纸下发 & 商户离线逃生包</h1>
        <p class="text-xs text-zinc-500 mt-0.5">
          严守“一机一平面耐水耐候标贴 + 型号防贴混铭牌” · 支持导出全量脱离平台离线 HTML 逃生压缩包
        </p>
      </div>
      <n-button type="primary" :loading="downloadingZip" @click="downloadBackup">
        下载商户离线逃生包 (offline-backup.zip)
      </n-button>
    </div>

    <div v-if="workspace" class="space-y-4">
      <div
        v-for="prod in workspace.products"
        :key="prod.id"
        class="bg-white rounded-2xl border border-stone-200 p-5 space-y-4"
      >
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-stone-100 pb-3">
          <div>
            <span class="font-mono text-xs font-bold px-2 py-0.5 rounded bg-zinc-900 text-white mr-2">
              {{ prod.model_code }}
            </span>
            <span class="text-sm font-bold text-zinc-900">{{ prod.name_i18n.zh || prod.name_i18n.en }}</span>
          </div>
        </div>

        <div v-for="ch in prod.channels" :key="ch.id" class="grid grid-cols-1 lg:grid-cols-2 gap-5 items-start">
          <!-- Sticker Live SVG Preview -->
          <div class="p-4 rounded-xl bg-stone-50 border border-stone-200 space-y-3">
            <div class="flex items-center justify-between text-xs">
              <span class="font-mono font-bold text-zinc-700">/{{ ch.short_code }}</span>
              <span class="text-zinc-500">扫码 {{ ch.real_scan_count }} 次 · 独立设备 {{ ch.unique_device_count }}</span>
            </div>

            <div class="bg-white p-3 rounded-lg border border-stone-200 flex justify-center">
              <img
                :src="`/api/v1/sticker/${ch.short_code}.svg?size=50x30&t=${cacheBust}`"
                alt="50x30 Sticker SVG"
                class="w-72 border border-stone-200 rounded"
              />
            </div>

            <div class="flex gap-2">
              <a
                :href="`/api/v1/sticker/${ch.short_code}.svg?size=50x30&download=1`"
                class="flex-1 text-center py-2 rounded-lg bg-zinc-900 text-white text-xs font-semibold hover:bg-zinc-800"
              >
                下载 50×30mm SVG
              </a>
              <a
                :href="`/api/v1/sticker/${ch.short_code}.svg?size=60x40&download=1`"
                class="flex-1 text-center py-2 rounded-lg border border-stone-300 bg-white text-zinc-800 text-xs font-semibold hover:bg-stone-50"
              >
                下载 60×40mm SVG
              </a>
            </div>
          </div>

          <!-- Compliance & Copy Hook Settings -->
          <div class="space-y-3">
            <div>
              <div class="text-xs font-semibold text-zinc-600 mb-1">渠道合规模式</div>
              <n-select
                v-model:value="formMap[ch.id].compliance"
                :options="complianceOpts"
              />
            </div>
            <div>
              <div class="text-xs font-semibold text-zinc-600 mb-1">防混贴角标 (型号声明)</div>
              <n-input v-model:value="formMap[ch.id].antiMix" />
            </div>
            <div>
              <div class="text-xs font-semibold text-zinc-600 mb-1">贴纸主标题利益钩子 (亚马逊模式禁止好评/返现词)</div>
              <n-input v-model:value="formMap[ch.id].titleZh" />
            </div>
            <n-button type="primary" size="small" @click="saveChannel(ch.id)">
              保存贴纸与合规策略
            </n-button>
          </div>
        </div>
      </div>

      <!-- Tenant Webhook & Support Contact Settings -->
      <div class="bg-white rounded-2xl border border-stone-200 p-5 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 class="text-sm font-bold text-zinc-900">企微 / 飞书群机器人推送 &amp; 免登核销提醒</h2>
            <p class="text-[11px] text-zinc-500">
              买家生成 4 位补发口令时，系统立即自动推送手机 1 秒免登核销魔法链接与防薅风险预警到售后群
            </p>
          </div>
          <n-button secondary size="small" :loading="testingHook" @click="onTestWebhook">
            测试推送一条消息
          </n-button>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div class="md:col-span-2">
            <n-input
              v-model:value="webhookUrl"
              placeholder="Webhook URL (如 https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=...)"
            />
          </div>
          <div>
            <n-input v-model:value="contactWechat" placeholder="值班主管微信号" />
          </div>
        </div>

        <div>
          <n-button type="primary" size="small" :loading="savingSettings" @click="onSaveSettings">
            保存群机器人推送配置
          </n-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { NButton, NInput, NSelect, useMessage } from 'naive-ui'
import { onMounted, reactive, ref } from 'vue'
import type { ChannelComplianceProfile, WorkspaceResponse } from '../types'
import {
  apiDownloadOfflineBackup,
  apiGetWorkspace,
  apiTestMerchantWebhook,
  apiUpdateChannelConfig,
  apiUpdateMerchantSettings,
} from '../utils/api'

const message = useMessage()
const workspace = ref<WorkspaceResponse | null>(null)
const downloadingZip = ref(false)
const savingSettings = ref(false)
const testingHook = ref(false)
const webhookUrl = ref('')
const contactWechat = ref('')
const cacheBust = ref(Date.now())

const formMap = reactive<
  Record<string, { compliance: ChannelComplianceProfile; antiMix: string; titleZh: string }>
>({})

const complianceOpts = [
  { label: 'STANDARD_DIRECT (国内/直连可放耗材商城)', value: 'STANDARD_DIRECT' },
  { label: 'AMAZON_PURE_SUPPORT (亚马逊纯净无外链合规)', value: 'AMAZON_PURE_SUPPORT' },
]

async function load() {
  workspace.value = await apiGetWorkspace()
  webhookUrl.value = workspace.value.tenant.notify_webhook_url || ''
  contactWechat.value = workspace.value.tenant.contact_wechat || ''
  for (const prod of workspace.value.products) {
    for (const ch of prod.channels) {
      formMap[ch.id] = {
        compliance: ch.channel_compliance_profile,
        antiMix: ch.sticker_config_json?.anti_mix_tag || prod.model_code,
        titleZh:
          ch.sticker_config_json?.title?.zh ||
          ch.sticker_config_json?.title?.en ||
          '扫码 1 分钟排查 / 缺件直接补发',
      }
    }
  }
}

async function onSaveSettings() {
  savingSettings.value = true
  try {
    await apiUpdateMerchantSettings({
      notify_webhook_url: webhookUrl.value,
      contact_wechat: contactWechat.value || null,
    })
    message.success('Webhook 推送配置已保存！')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '保存失败')
  } finally {
    savingSettings.value = false
  }
}

async function onTestWebhook() {
  testingHook.value = true
  try {
    const res = await apiTestMerchantWebhook()
    message.success(res.detail || '测试推送成功')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '测试失败')
  } finally {
    testingHook.value = false
  }
}

async function saveChannel(channelId: string) {
  const f = formMap[channelId]
  try {
    await apiUpdateChannelConfig(channelId, {
      channel_compliance_profile: f.compliance,
      sticker_config_json: {
        anti_mix_tag: f.antiMix,
        title: { zh: f.titleZh, en: 'Setup Help / Error Fix / Replacement Parts' },
      },
    })
    cacheBust.value = Date.now()
    message.success('渠道合规与贴纸钩子已更新！')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '保存失败（请检查合规禁忌词）')
  }
}

async function downloadBackup() {
  downloadingZip.value = true
  try {
    await apiDownloadOfflineBackup()
    message.success('商户离线逃生压缩包下载已启动')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '下载失败')
  } finally {
    downloadingZip.value = false
  }
}

onMounted(load)
</script>
