import { createRouter, createWebHistory } from 'vue-router'
import AiView from './views/AiView.vue'
import DemoHubView from './views/DemoHubView.vue'
import FaultPickerView from './views/FaultPickerView.vue'
import LandingView from './views/LandingView.vue'
import PartsView from './views/PartsView.vue'
import PublishedTaskView from './views/PublishedTaskView.vue'
import ServiceView from './views/ServiceView.vue'
import StepPlayerView from './views/StepPlayerView.vue'
import UnboxingView from './views/UnboxingView.vue'
import VoucherView from './views/VoucherView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/demo' },
    { path: '/demo', name: 'demo', component: DemoHubView },
    { path: '/m/v/:token', redirect: '/demo' },
    { path: '/s/:shortCode', name: 'landing', component: LandingView },
    { path: '/s/:shortCode/ai', name: 'ai', component: AiView },
    { path: '/s/:shortCode/parts', name: 'parts', component: PartsView },
    { path: '/s/:shortCode/service', name: 'service', component: ServiceView },
    { path: '/s/:shortCode/tasks', name: 'published-tasks', component: PublishedTaskView },
    { path: '/s/:shortCode/unboxing', name: 'unboxing', component: UnboxingView },
    { path: '/s/:shortCode/steps/:scene', name: 'steps', component: StepPlayerView },
    { path: '/s/:shortCode/faults', name: 'faults', component: FaultPickerView },
    { path: '/s/:shortCode/voucher', name: 'voucher', component: VoucherView },
  ],
})
