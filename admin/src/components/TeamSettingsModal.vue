<template>
  <div
    v-if="show"
    role="dialog"
    aria-modal="true"
    class="fixed inset-0 z-50 bg-black/50 flex items-end justify-center p-0 min-[600px]:items-center min-[600px]:p-4"
    @click.self="close"
  >
    <div class="w-full max-w-none min-[600px]:max-w-xl max-h-[92dvh] min-[600px]:max-h-[88vh] bg-white rounded-t-[16px] min-[600px]:rounded-xl border-t min-[600px]:border border-[#E5E7EB] shadow-xl flex flex-col overflow-hidden pb-[env(safe-area-inset-bottom)] min-[600px]:pb-0">
      <!-- Mobile Bottom Sheet Drag Indicator (< 600px) -->
      <div class="min-[600px]:hidden flex justify-center pt-2.5 pb-0.5 shrink-0">
        <span class="w-9 h-1 rounded-full bg-[#D1D5DB]" />
      </div>

      <!-- Header -->
      <div class="px-4 min-[600px]:px-5 py-3 min-[600px]:py-3.5 border-b border-[#E5E7EB] flex items-center justify-between gap-2 shrink-0">
        <div class="min-w-0">
          <h3 class="text-sm font-bold text-[#111827] m-0">
            {{ auth.isOwner ? loc.bi('团队客服与账号设置', 'Team & Account Settings') : loc.bi('修改个人登录密码', 'Change Password') }}
          </h3>
          <p class="text-[11px] text-[#6B7280] m-0 mt-0.5 truncate">
            {{ loc.bi('当前登录：', 'Signed in: ') }}{{ auth.user?.username }}（{{ auth.isOwner ? loc.bi('老板 · 全部权限', 'Owner · Full Access') : loc.bi('客服 · 仅核销台', 'Support · Claims Only') }}）
          </p>
        </div>
        <button
          type="button"
          :aria-label="loc.bi('关闭弹窗', 'Close modal')"
          class="w-10 h-10 -mr-1 min-[600px]:mr-0 min-[600px]:w-7 min-[600px]:h-7 rounded-lg text-[#6B7280] hover:text-[#111827] hover:bg-[#F3F4F6] flex items-center justify-center cursor-pointer shrink-0"
          @click="close"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <!-- Owner Tab Bar -->
      <div v-if="auth.isOwner" class="px-4 min-[600px]:px-5 border-b border-[#E5E7EB] bg-[#F9FAFB] flex items-center gap-5 shrink-0">
        <button
          type="button"
          class="min-h-[44px] min-[600px]:min-h-0 py-2.5 border-b-2 text-xs transition cursor-pointer -mb-px"
          :class="activeTab === 'team' ? 'border-[#111827] text-[#111827] font-semibold' : 'border-transparent text-[#6B7280] hover:text-[#111827]'"
          @click="activeTab = 'team'"
        >
          {{ loc.bi('团队客服管理', 'Team Members') }}
        </button>
        <button
          type="button"
          class="min-h-[44px] min-[600px]:min-h-0 py-2.5 border-b-2 text-xs transition cursor-pointer -mb-px"
          :class="activeTab === 'password' ? 'border-[#111827] text-[#111827] font-semibold' : 'border-transparent text-[#6B7280] hover:text-[#111827]'"
          @click="activeTab = 'password'"
        >
          {{ loc.bi('修改当前密码', 'Change Password') }}
        </button>
      </div>

      <!-- Body -->
      <div class="p-4 min-[600px]:p-5 overflow-y-auto ak-scroll space-y-4 flex-1">
        <!-- TAB 1: Owner Team CS Management -->
        <template v-if="auth.isOwner && activeTab === 'team'">
          <form
            class="p-3.5 rounded-[10px] border border-[#E5E7EB] bg-[#F9FAFB] space-y-2.5"
            @submit.prevent="handleCreateCs"
          >
            <div class="text-xs font-semibold text-[#111827]">{{ loc.bi('新增一线客服账号（仅可登录核销台）', 'Add Support Agent (Claims Desk Only)') }}</div>
            <div class="grid grid-cols-1 sm:grid-cols-[1fr_1fr_auto] gap-2">
              <input
                v-model="newUsername"
                type="text"
                maxlength="32"
                :placeholder="loc.bi('客服账号（如 kf_wang）', 'Username (e.g. cs_alex)')"
                class="h-11 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E7EB] bg-white text-[16px] min-[600px]:text-xs text-[#111827] focus:outline-none focus:border-[#2563EB]"
              />
              <input
                v-model="newPassword"
                type="password"
                maxlength="64"
                :placeholder="loc.bi('初始密码（至少 6 位）', 'Initial password (6+ chars)')"
                class="h-11 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E7EB] bg-white text-[16px] min-[600px]:text-xs text-[#111827] focus:outline-none focus:border-[#2563EB]"
              />
              <button
                type="submit"
                :disabled="creatingUser || !isValidUsername || newPassword.trim().length < 6"
                class="w-full min-[600px]:w-auto h-11 min-[600px]:h-9 px-3.5 rounded-[8px] bg-[#111827] hover:bg-[#1F2937] disabled:opacity-50 text-white text-sm min-[600px]:text-xs font-semibold inline-flex items-center justify-center gap-1 cursor-pointer whitespace-nowrap"
              >
                <UserPlus class="w-3.5 h-3.5" />
                <span>{{ creatingUser ? loc.bi('添加中...', 'Adding...') : loc.bi('新增客服', 'Add Agent') }}</span>
              </button>
            </div>
            <p
              v-if="newUsername.trim() && !isValidUsername"
              class="text-[11px] text-[#B91C1C] m-0"
            >
              {{ loc.bi('账号须为 3–32 位字母、数字、下划线（_）、点（.）或短横线（-）', 'Username must be 3–32 chars (letters, digits, _, ., -)') }}
            </p>
          </form>

          <div v-if="loadingUsers" class="py-6 text-center text-xs text-[#6B7280]">
            {{ loc.bi('正在加载团队成员...', 'Loading team members...') }}
          </div>

          <div v-else class="rounded-[10px] border border-[#E5E7EB] overflow-hidden divide-y divide-[#F3F4F6]">
            <div
              v-for="member in teamUsers"
              :key="member.id"
              class="px-3.5 py-3 min-[600px]:py-2.5 bg-white space-y-2"
            >
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div class="flex items-center gap-2 min-w-0">
                  <span class="font-mono text-xs font-bold text-[#111827] truncate">{{ member.username }}</span>
                  <span
                    class="px-1.5 py-0.5 rounded text-[10px] font-medium shrink-0"
                    :class="member.role === 'owner' ? 'bg-[#111827] text-white' : 'bg-[#F3F4F6] text-[#374151]'"
                  >
                    {{ member.role === 'owner' ? loc.bi('老板', 'Owner') : loc.bi('客服', 'Support') }}
                  </span>
                  <span
                    class="px-1.5 py-0.5 rounded text-[10px] font-medium shrink-0"
                    :class="member.is_active ? 'bg-[#ECFDF5] text-[#059669]' : 'bg-[#FEF2F2] text-[#B91C1C]'"
                  >
                    {{ member.is_active ? loc.bi('启用中', 'Active') : loc.bi('已停用', 'Disabled') }}
                  </span>
                </div>

                <div class="w-full min-[600px]:w-auto flex flex-wrap items-center justify-between min-[600px]:justify-end gap-2 shrink-0">
                  <span class="text-[11px] text-[#6B7280] font-mono tabular-nums">
                    {{ loc.bi(`核销 ${member.verified_count} 单`, `${member.verified_count} verified`) }}
                  </span>

                  <div v-if="member.role !== 'owner' && member.id !== auth.user?.id" class="flex items-center gap-2">
                    <button
                      type="button"
                      class="h-9 min-[600px]:h-7 px-3 min-[600px]:px-2 rounded border border-[#E5E7EB] bg-[#F9FAFB] hover:bg-[#F3F4F6] text-xs min-[600px]:text-[11px] font-medium text-[#374151] cursor-pointer"
                      @click="startResetPassword(member.id)"
                    >
                      {{ loc.bi('重置密码', 'Reset Password') }}
                    </button>
                    <button
                      type="button"
                      :disabled="updatingUserId === member.id"
                      class="h-9 min-[600px]:h-7 px-3 min-[600px]:px-2 rounded border text-xs min-[600px]:text-[11px] font-medium transition cursor-pointer"
                      :class="
                        member.is_active
                          ? 'border-[#FECACA] bg-[#FEF2F2] text-[#B91C1C] hover:bg-[#FEE2E2]'
                          : 'border-[#A7F3D0] bg-[#ECFDF5] text-[#059669] hover:bg-[#D1FAE5]'
                      "
                      @click="toggleUserActive(member)"
                    >
                      {{ member.is_active ? loc.bi('停用', 'Disable') : loc.bi('启用', 'Enable') }}
                    </button>
                  </div>
                </div>
              </div>

              <!-- Inline Reset Password Strip -->
              <div
                v-if="resettingUserId === member.id"
                class="flex flex-wrap min-[600px]:flex-nowrap items-center gap-2 pt-1"
              >
                <input
                  v-model="resetPasswordValue"
                  type="password"
                  maxlength="64"
                  :placeholder="loc.bi('输入新密码（至少 6 位）', 'New password (6+ chars)')"
                  class="flex-1 min-w-[160px] h-10 min-[600px]:h-8 px-2.5 rounded-[6px] border border-[#E5E7EB] bg-[#F9FAFB] text-[16px] min-[600px]:text-xs text-[#111827] focus:outline-none focus:border-[#2563EB]"
                />
                <button
                  type="button"
                  :disabled="updatingUserId === member.id || resetPasswordValue.trim().length < 6"
                  class="h-10 min-[600px]:h-8 px-3 rounded-[6px] bg-[#2563EB] text-white text-xs min-[600px]:text-[11px] font-semibold disabled:opacity-50 cursor-pointer shrink-0"
                  @click="confirmResetPassword(member)"
                >
                  {{ loc.bi('保存新密码', 'Save') }}
                </button>
                <button
                  type="button"
                  class="h-10 min-[600px]:h-8 px-2.5 min-[600px]:px-2 text-xs min-[600px]:text-[11px] text-[#6B7280] hover:text-[#111827] cursor-pointer shrink-0"
                  @click="resettingUserId = ''"
                >
                  {{ loc.bi('取消', 'Cancel') }}
                </button>
              </div>
            </div>
          </div>
        </template>

        <!-- TAB 2: Change Own Password (Owner & CS) -->
        <form v-else class="space-y-3" @submit.prevent="handleChangeMyPassword">
          <div>
            <label class="block text-xs font-medium text-[#374151] mb-1">{{ loc.bi('当前原密码', 'Current Password') }}</label>
            <input
              v-model="oldPwd"
              type="password"
              autocomplete="current-password"
              :placeholder="loc.bi('输入当前登录密码', 'Enter current password')"
              class="w-full h-11 min-[600px]:h-9.5 px-3 rounded-[8px] border border-[#E5E7EB] bg-white text-[16px] min-[600px]:text-xs text-[#111827] focus:outline-none focus:border-[#2563EB]"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-[#374151] mb-1">{{ loc.bi('新密码（至少 6 位）', 'New Password (6+ chars)') }}</label>
            <input
              v-model="newPwd"
              type="password"
              autocomplete="new-password"
              :placeholder="loc.bi('输入新密码', 'Enter new password')"
              class="w-full h-11 min-[600px]:h-9.5 px-3 rounded-[8px] border border-[#E5E7EB] bg-white text-[16px] min-[600px]:text-xs text-[#111827] focus:outline-none focus:border-[#2563EB]"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-[#374151] mb-1">{{ loc.bi('确认新密码', 'Confirm New Password') }}</label>
            <input
              v-model="confirmPwd"
              type="password"
              autocomplete="new-password"
              :placeholder="loc.bi('再次输入新密码', 'Re-enter new password')"
              class="w-full h-11 min-[600px]:h-9.5 px-3 rounded-[8px] border border-[#E5E7EB] bg-white text-[16px] min-[600px]:text-xs text-[#111827] focus:outline-none focus:border-[#2563EB]"
            />
          </div>
          <div class="pt-1 flex justify-end">
            <button
              type="submit"
              :disabled="changingPwd || !oldPwd || newPwd.trim().length < 6"
              class="w-full min-[600px]:w-auto h-11 min-[600px]:h-9 px-4 rounded-[8px] bg-[#111827] hover:bg-[#1F2937] disabled:opacity-50 text-white text-sm min-[600px]:text-xs font-semibold cursor-pointer"
            >
              {{ changingPwd ? loc.bi('更新中...', 'Updating...') : loc.bi('确认修改密码', 'Update Password') }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { UserPlus, X } from 'lucide-vue-next'
import { useMessage } from 'naive-ui'
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useAuthStore } from '../stores/useAuthStore'
import { useLocaleStore } from '../stores/useLocaleStore'
import type { MerchantTeamUserDTO } from '../types'
import {
  apiChangeMyPassword,
  apiCreateMerchantUser,
  apiListMerchantUsers,
  apiUpdateMerchantUser,
} from '../utils/api'

const props = defineProps<{ show: boolean }>()
const emit = defineEmits<{ (e: 'update:show', v: boolean): void }>()

const auth = useAuthStore()
const loc = useLocaleStore()
const message = useMessage()

const activeTab = ref<'team' | 'password'>('team')
const loadingUsers = ref(false)
const teamUsers = ref<MerchantTeamUserDTO[]>([])
const newUsername = ref('')
const newPassword = ref('')
const creatingUser = ref(false)
const updatingUserId = ref('')
const resettingUserId = ref('')
const resetPasswordValue = ref('')

const oldPwd = ref('')
const newPwd = ref('')
const confirmPwd = ref('')
const changingPwd = ref(false)

const USERNAME_RE = /^[a-zA-Z0-9_.-]{3,32}$/
const isValidUsername = computed(() => USERNAME_RE.test(newUsername.value.trim()))

function resetTransientInputs() {
  newUsername.value = ''
  newPassword.value = ''
  resettingUserId.value = ''
  resetPasswordValue.value = ''
  oldPwd.value = ''
  newPwd.value = ''
  confirmPwd.value = ''
}

function close() {
  resetTransientInputs()
  emit('update:show', false)
}

async function fetchUsers() {
  if (!auth.isOwner) return
  loadingUsers.value = true
  try {
    const res = await apiListMerchantUsers()
    teamUsers.value = res.items || []
  } catch (err: any) {
    message.error(err?.message || loc.bi('加载团队列表失败', 'Failed to load team'))
  } finally {
    loadingUsers.value = false
  }
}

async function handleCreateCs() {
  if (!isValidUsername.value) {
    message.warning(loc.bi('客服账号须为 3–32 位字母、数字、下划线或点号', 'Username must be 3–32 chars (letters, digits, _, ., -)'))
    return
  }
  if (newPassword.value.trim().length < 6) return
  creatingUser.value = true
  try {
    const created = await apiCreateMerchantUser({
      username: newUsername.value.trim(),
      password: newPassword.value,
    })
    teamUsers.value.push(created)
    newUsername.value = ''
    newPassword.value = ''
    message.success(loc.bi(`已新增客服账号 ${created.username}`, `Added agent ${created.username}`))
  } catch (err: any) {
    message.error(err?.message || loc.bi('新增客服账号失败', 'Failed to add agent'))
  } finally {
    creatingUser.value = false
  }
}

async function toggleUserActive(member: MerchantTeamUserDTO) {
  updatingUserId.value = member.id
  try {
    const updated = await apiUpdateMerchantUser(member.id, {
      is_active: !member.is_active,
    })
    const idx = teamUsers.value.findIndex((u) => u.id === member.id)
    if (idx >= 0) teamUsers.value[idx] = updated
    message.success(updated.is_active ? loc.bi(`已重新启用 ${updated.username}`, `Enabled ${updated.username}`) : loc.bi(`已停用 ${updated.username}（无法登录）`, `Disabled ${updated.username}`))
  } catch (err: any) {
    message.error(err?.message || loc.bi('更新状态失败', 'Failed to update status'))
  } finally {
    updatingUserId.value = ''
  }
}

function startResetPassword(userId: string) {
  resettingUserId.value = userId
  resetPasswordValue.value = ''
}

async function confirmResetPassword(member: MerchantTeamUserDTO) {
  if (resetPasswordValue.value.trim().length < 6) return
  updatingUserId.value = member.id
  try {
    await apiUpdateMerchantUser(member.id, { new_password: resetPasswordValue.value })
    resettingUserId.value = ''
    resetPasswordValue.value = ''
    message.success(loc.bi(`已重置 ${member.username} 的登录密码`, `Reset password for ${member.username}`))
  } catch (err: any) {
    message.error(err?.message || loc.bi('重置密码失败', 'Failed to reset password'))
  } finally {
    updatingUserId.value = ''
  }
}

async function handleChangeMyPassword() {
  if (newPwd.value !== confirmPwd.value) {
    message.warning(loc.bi('两次输入的新密码不一致', 'Passwords do not match'))
    return
  }
  changingPwd.value = true
  try {
    const res = await apiChangeMyPassword({
      old_password: oldPwd.value,
      new_password: newPwd.value,
    })
    if (res.access_token) {
      auth.updateToken(res.access_token)
    }
    oldPwd.value = ''
    newPwd.value = ''
    confirmPwd.value = ''
    message.success(loc.bi('当前账号密码已修改', 'Password updated'))
    close()
  } catch (err: any) {
    message.error(err?.message || loc.bi('密码修改失败', 'Failed to update password'))
  } finally {
    changingPwd.value = false
  }
}

watch(
  () => props.show,
  (val) => {
    if (val) {
      activeTab.value = auth.isOwner ? 'team' : 'password'
      resettingUserId.value = ''
      if (auth.isOwner) {
        void fetchUsers()
      }
    } else {
      resetTransientInputs()
    }
  },
)

watch(
  () => auth.user?.id,
  () => {
    teamUsers.value = []
    resetTransientInputs()
  },
)

function onEsc(e: KeyboardEvent) {
  if (e.key === 'Escape' && props.show) close()
}

onMounted(() => window.addEventListener('keydown', onEsc))
onUnmounted(() => window.removeEventListener('keydown', onEsc))
</script>
