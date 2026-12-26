<script setup lang="ts">
import { useRouter, useRoute } from 'vue-router'
import { onMounted, onUnmounted, ref, computed, watchEffect } from 'vue'
import Login from './Login.vue'
import { api, day, message } from './api'
import { accountsPath, session, can, names, type Identity } from './session'
const route = useRoute(),
  error = ref('')
const tabs = ['Tổng quan', 'Báo giá', 'Bảng giá vật tư', 'Kho vật tư', 'Đối chiếu chi phí', 'Nhân viên']
const router = useRouter()
const links = computed(() => [
  can('quotes.read') ? '/bao-gia' : '',
  can('quotes.write') ? '/bao-gia/tao' : '',
  can('prices.preview') ? '/vat-tu/nhap-gia' : '',
  can('stock.read') ? '/kho/ton-kho' : '',
  can('reconciliation.read')
    ? '/don-hang/' + (route.params.code || route.query.order || 'chon') + '/doi-chieu'
    : '',
  session.value?.user?.role === 'admin' ? accountsPath : '',
])
const allowed = computed(() =>
  route.meta.mobile
    ? can('stock.return')
    : route.meta.review
      ? can('quotes.read')
      : !!links.value[Number(route.meta.tab)],
)
const home = computed(() => links.value[5] || links.value.find(Boolean))
watchEffect(() => {
  if (session.value?.user && route.matched.length && !allowed.value && home.value)
    void router.replace(home.value)
})
async function refresh(logout = false) {
  error.value = ''
  try {
    session.value = await api<Identity>(
      logout ? '/auth/logout' : '/auth/session',
      logout ? {} : undefined,
    )
  } catch (e) {
    error.value = message(e)
  }
}
// Recheck an open tab without restoring an old session after a concurrent logout.
let checking = false
let interval: number
async function recheck() {
  const current = session.value
  if (!current?.user || checking || document.hidden) return
  checking = true
  try {
    const latest = await api<Identity>('/auth/session')
    if (current === session.value) session.value = latest
  } catch {
    // A connection failure does not determine whether a session was revoked.
  } finally {
    checking = false
  }
}
onMounted(() => {
  void refresh()
  window.addEventListener('focus', recheck)
  interval = window.setInterval(recheck, 30000)
})
onUnmounted(() => {
  window.removeEventListener('focus', recheck)
  window.clearInterval(interval)
})
</script>
<template>
  <p v-if="error" role="alert">
    {{ error }}
    <button @click="refresh()">Thử lại</button>
  </p>
  <Login v-if="session && !session.user" />
  <main v-else-if="session?.user && !allowed" class="login">
    <section v-if="!home">
      <h2>Chưa được cấp quyền</h2>
      <p class="my-5">Liên hệ quản trị viên để được cấp quyền làm việc.</p>
      <button class="btn" @click="refresh(true)">Đăng xuất</button>
    </section>
  </main>
  <RouterView
    v-else-if="session?.user && route.meta.mobile"
    :key="session.user.username + ':' + route.fullPath"
  />
  <div v-else-if="session?.user" class="shell">
    <aside>
      <div class="brand">
        <span class="mark"></span>
        PanelCost
      </div>
      <div class="plant">XƯỞNG VŨ ĐẠT</div>
      <nav>
        <template v-for="(t, i) in tabs" :key="t">
          <RouterLink v-if="links[i]" :class="{ chosen: i === route.meta.tab }" :to="links[i]">
            <svg
              v-if="i === 5"
              class="icon !border-0"
              viewBox="0 0 20 20"
              fill="none"
              stroke="currentColor"
              stroke-width="1.5"
              aria-hidden="true"
            >
              <circle cx="7" cy="6" r="3.3" />
              <path d="M1 18v-2a6 5 0 0 1 12 0v2M13 3a3.3 3.3 0 0 1 0 6.5M15 11a5 5 0 0 1 4 5v2" />
            </svg>
            <span v-else :class="'icon i' + i"></span>
            {{ t }}
          </RouterLink>
        </template>
      </nav>
      <div class="user">
        <b class="shrink-0">
          {{
            session.user.name
              .split(' ')
              .filter((_, i, parts) => i === 0 || i === parts.length - 1)
              .map((x) => x[0].toLocaleUpperCase('vi'))
              .join('')
          }}
        </b>
        <div class="min-w-0 truncate" :title="session.user.name">
          {{ session.user.name }}
          <small>{{ names[session.user.role] }}</small>
        </div>
        <button title="Đăng xuất" aria-label="Đăng xuất" class="ml-auto" @click="refresh(true)">
          ↪
        </button>
      </div>
    </aside>
    <main>
      <header>
        Không gian làm việc
        <span class="mx-5 opacity-60">/</span>
        <strong>{{ tabs[Number(route.meta.tab)] }}</strong>
        <div class="grow"></div>
        <span v-if="session.demo" class="badge info">Dữ liệu mẫu</span>
        <span class="ml-20">{{ day(session.date) }}</span>
      </header>
      <article><RouterView :key="session.user.username + ':' + route.fullPath" /></article>
    </main>
  </div>
</template>
