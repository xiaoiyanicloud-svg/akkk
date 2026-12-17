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
    { path: '/', name: 'claims', component: VoucherVerifyView },
    { path: '/dashboard', name: 'dashboard', component: DashboardSavingsView, meta: { ownerOnly: true } },
    { path: '/guides', name: 'guides', component: GuideBuilderForm, meta: { ownerOnly: true } },
    { path: '/stickers', name: 'stickers', component: StickerAndBackupView, meta: { ownerOnly: true } },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (!to.meta.public && !auth.isAuthenticated) {
    return { name: 'login', query: to.fullPath && to.fullPath !== '/' ? { redirect: to.fullPath } : undefined }
  }
  if (to.name === 'login' && auth.isAuthenticated && to.query.logout !== '1') {
    return { name: 'claims' }
  }
  if (to.meta.ownerOnly && !auth.isOwner) {
    return { name: 'claims' }
  }
  return true
})
