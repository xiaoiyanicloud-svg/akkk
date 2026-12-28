import { createRouter, createWebHistory, type RouteLocationNormalizedLoaded } from 'vue-router'
import LandingView from './views/LandingView.vue'
import PublishedTaskView from './views/PublishedTaskView.vue'

// 旧书签可定位一级栏目或查询，但不能替用户认款。
export function publishedLocation(route: RouteLocationNormalizedLoaded) {
  const query: RouteLocationNormalizedLoaded['query'] = {}
  for (const key of ['entry', 'lang', 'target', 'variant', 'pack', 'spec']) {
    const value = route.query[key]
    if (value !== undefined) query[key] = value
  }
  if (['ai', 'parts', 'service'].includes(String(route.name))) query.target = String(route.name)
  return { name: 'published-tasks', params: { shortCode: route.params.shortCode }, query }
}

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/demo' },
    { path: '/demo', name: 'demo', component: () => import('./views/DemoHubView.vue') },
    { path: '/m/v/:token', redirect: '/demo' },
    { path: '/s/:shortCode', name: 'landing', component: LandingView },
    { path: '/s/:shortCode/ai', name: 'ai', component: () => import('./views/AiView.vue') },
    { path: '/s/:shortCode/parts', name: 'parts', component: () => import('./views/PartsView.vue') },
    { path: '/s/:shortCode/service', name: 'service', component: () => import('./views/ServiceView.vue') },
    { path: '/s/:shortCode/tasks', name: 'published-tasks', component: PublishedTaskView },
    { path: '/s/:shortCode/unboxing', name: 'unboxing', component: () => import('./views/UnboxingView.vue') },
    { path: '/s/:shortCode/steps/:scene', name: 'steps', component: () => import('./views/StepPlayerView.vue') },
    { path: '/s/:shortCode/faults', name: 'faults', component: () => import('./views/FaultPickerView.vue') },
    { path: '/s/:shortCode/voucher', name: 'voucher', component: () => import('./views/VoucherView.vue') },
  ],
})
