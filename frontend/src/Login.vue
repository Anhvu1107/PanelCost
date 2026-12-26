<script setup lang="ts">
import { ref } from 'vue'
import { api, message } from './api'
import { accountsPath, session, type Identity } from './session'
import { useRoute, useRouter } from 'vue-router'
const username = ref(''),
  password = ref(''),
  busy = ref(false),
  error = ref('')
const router = useRouter(),
  route = useRoute()
async function login() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    const next = await api<Identity>('/auth/login', {
      username: username.value,
      password: password.value,
    })
    password.value = ''
    if (next.user?.role === 'admin' && route.path === '/bao-gia') await router.replace(accountsPath)
    session.value = next
  } catch (e) {
    error.value = message(e)
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <main class="login">
    <form class="grid gap-5" @submit.prevent="login">
      <div class="brand">
        <span class="mark"></span>
        PanelCost
      </div>
      <section class="grid gap-5">
        <h2>Đăng nhập</h2>
        <label>
          Tài khoản
          <input
            v-model.trim="username"
            name="username"
            class="input"
            autocomplete="username"
            required
          />
        </label>
        <label>
          Mật khẩu
          <input
            v-model="password"
            name="password"
            class="input"
            type="password"
            autocomplete="current-password"
            required
          />
        </label>
        <p v-if="error" role="alert">{{ error }}</p>
        <button class="btn" :disabled="busy">{{ busy ? 'Đang kiểm tra…' : 'Đăng nhập' }}</button>
      </section>
    </form>
  </main>
</template>
