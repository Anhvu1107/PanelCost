import { api } from './api'
import type { Summary } from './types'
import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import '@fontsource-variable/inter'
import './style.css'
import App from './App.vue'
import Prices from './Prices.vue'
import Reconcile from './Reconcile.vue'
import Mobile from './Mobile.vue'
import Stock from './Stock.vue'
import Dashboard from './Dashboard.vue'
import Review from './Review.vue'
import Editor from './Editor.vue'
import Accounts from './Accounts.vue'
import { accountsPath } from './session'
const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/bao-gia' },
    { path: accountsPath, component: Accounts, meta: { tab: 5 } },
    { path: '/vat-tu/nhap-gia', component: Prices, meta: { tab: 2 } },
    { path: '/m/kho', component: Mobile, meta: { mobile: true } },
    { path: '/m/kho/tra/:code', component: Mobile, meta: { mobile: true } },
    { path: '/m/kho/phieu/:reference', component: Mobile, meta: { mobile: true } },
    {
      path: '/don-hang/chon/doi-chieu',
      component: Reconcile,
      meta: { tab: 4 },
      beforeEnter: async () => {
        try {
          const { quotes } = await api<Summary>('/quotes')
          const first = quotes.find((q) => q.status === 'approved' || q.status === 'signed') || quotes[0]
          if (first) return '/don-hang/' + first.code + '/doi-chieu'
        } catch {
          return '/bao-gia'
        }
        return '/bao-gia'
      },
    },
    { path: '/don-hang/:code/doi-chieu', component: Reconcile, meta: { tab: 4 } },
    { path: '/kho/nhat-ky', component: Stock, meta: { tab: 3 } },
    { path: '/kho/ton-kho', component: Stock, meta: { tab: 3 } },
    { path: '/bao-gia', component: Dashboard, meta: { tab: 0 } },
    { path: '/bao-gia/:code/duyet', component: Review, meta: { tab: 1, review: true } },
    { path: '/bao-gia/:code/sua', component: Editor, meta: { tab: 1 } },
    { path: '/bao-gia/tao', component: Editor, meta: { tab: 1 } },
  ],
})
createApp(App).use(router).mount('#app')
