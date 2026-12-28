import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from './stores/useAuthStore'
import LoginView from './views/LoginView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'login', component: LoginView, meta: { public: true } },
    { path: '/', name: 'claims', component: () => import('./views/VoucherVerifyView.vue') },
    { path: '/dashboard', name: 'dashboard', component: () => import('./views/DashboardSavingsView.vue'), meta: { ownerOnly: true } },
    { path: '/guides', name: 'guides', component: () => import('./views/GuideBuilderForm.vue'), meta: { ownerOnly: true } },
    { path: '/stickers', name: 'stickers', component: () => import('./views/StickerAndBackupView.vue'), meta: { ownerOnly: true } },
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
