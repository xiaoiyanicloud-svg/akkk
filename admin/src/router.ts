import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from './stores/useAuthStore'
import DashboardSavingsView from './views/DashboardSavingsView.vue'
import GuideBuilderForm from './views/GuideBuilderForm.vue'
import LoginView from './views/LoginView.vue'
import StickerAndBackupView from './views/StickerAndBackupView.vue'
import VoucherVerifyView from './views/VoucherVerifyView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'login', component: LoginView, meta: { public: true } },
    { path: '/', name: 'dashboard', component: DashboardSavingsView },
    { path: '/vouchers', name: 'vouchers', component: VoucherVerifyView },
    { path: '/guides', name: 'guides', component: GuideBuilderForm },
    { path: '/stickers', name: 'stickers', component: StickerAndBackupView },
  ],
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (!to.meta.public && !auth.isAuthenticated) {
    return { name: 'login' }
  }
  if (to.name === 'login' && auth.isAuthenticated) {
    return { name: 'dashboard' }
  }
  return true
})
