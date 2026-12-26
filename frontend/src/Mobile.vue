<script setup lang="ts">
import { ref, onMounted, watch, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, message, num } from './api'
import { session } from './session'
import { type Inventory, type Slip, newRef } from './stock'
const route = useRoute(),
  router = useRouter()
const data = ref<Inventory>(),
  receipt = ref<Slip>(),
  busy = ref(false),
  error = ref('')
const code = ref(String(route.params.code || '')),
  lot = ref(''),
  reference = ref('')
const qty = ref(''),
  note = ref(''),
  used = ref<string | null>()
const order = computed(() => data.value?.orders.find((o) => o.code === code.value))
const lots = computed(() => data.value?.lots.filter((l) => l.sku === order.value?.sku) || [])
const material = computed(() => lots.value.find((l) => l.lot === lot.value))
let revision = 0
async function update() {
  const stamp = ++revision
  used.value = undefined
  error.value = ''
  if (!lot.value || !qty.value || Number(qty.value) <= 0) return
  try {
    const info = await api<{ used: string | null }>(
      '/stock/returns/' +
        code.value +
        '?lot=' +
        encodeURIComponent(lot.value) +
        '&quantity=' +
        encodeURIComponent(qty.value),
    )
    if (stamp === revision) used.value = info.used
  } catch (e) {
    if (stamp === revision) error.value = message(e)
  }
}
function choose() {
  used.value = undefined
  lot.value =
    lots.value.find((l) =>
      data.value?.movements.some((m) => m.order === code.value && m.lot === l.lot && m.kind === 'ISSUE'),
    )?.lot || lots.value[0]?.lot
  const demo =
    session.value?.demo &&
    code.value === 'PC-001' &&
    !data.value?.movements.some((m) => m.reference === 'PT-004')
  reference.value = demo ? 'PT-004' : newRef('PT')
  qty.value = demo ? '5' : ''
  note.value = demo ? 'Tôn dư còn sử dụng được' : ''
}
watch([qty, lot, code], update, { flush: 'sync' })
onMounted(async () => {
  try {
    if (route.params.reference) {
      const slip = await api<Slip>(
        '/stock/movements/' + encodeURIComponent(String(route.params.reference)),
      )
      if (slip.kind !== 'RETURN' || slip.unit !== 'm2' || !slip.sku.startsWith('TON-'))
        throw new Error('Không phải phiếu trả tôn.')
      receipt.value = slip
      return
    }
    data.value = await api<Inventory>('/stock')
    if (!code.value) code.value = data.value.orders[0]?.code || ''
    choose()
  } catch (e) {
    error.value = message(e)
  }
})
async function logout() {
  try {
    session.value = await api('/auth/logout', {})
  } catch (e) {
    error.value = message(e)
  }
}
async function submit() {
  if (busy.value || used.value == null) return
  busy.value = true
  error.value = ''
  try {
    const response = await api<Slip>('/stock/movements', {
      key: reference.value,
      reference: reference.value,
      kind: 'RETURN',
      lot: lot.value,
      order: code.value,
      unit: 'm2',
      quantity: qty.value,
      note: note.value,
    })
    await router.replace('/m/kho/phieu/' + response.reference)
  } catch (e) {
    error.value = message(e)
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <div class="mobile">
    <div class="mobile-head">
      <div class="brand">
        <span class="mark"></span>
        PanelCost
      </div>
      Kho vật tư
    </div>
    <p v-if="error" role="alert">{{ error }}</p>
    <main v-if="error && !data && !receipt">
      <RouterLink class="btn w-full" replace to="/m/kho">Quay lại phiếu trả</RouterLink>
      <button class="link w-full mt-7" @click="logout">Đăng xuất</button>
    </main>
    <main v-else-if="receipt" class="confirmed">
      <div class="tick positive">✓</div>
      <h1>Đã trả {{ num(receipt.quantity) }} m² về kho</h1>
      <p>Phiếu {{ receipt.reference }} đã ghi nhận một lần.</p>
      <section>
        <div class="between">
          Mã đơn
          <b>{{ receipt.order }}</b>
        </div>
        <div class="between">
          Vật tư
          <b>{{ receipt.sku }}</b>
        </div>
        <div class="between">
          Lô vật tư
          <b>{{ receipt.lot }}</b>
        </div>
        <hr />
        <div class="between text-lg">
          Thực dùng
          <b class="good">{{ num(receipt.used) }} m²</b>
        </div>
      </section>
      <p>Quản lý có thể đối chiếu chi phí.</p>
      <RouterLink class="btn w-full" replace :to="'/m/kho/tra/' + receipt.order">
        Quay lại phiếu trả
      </RouterLink>
    </main>
    <main v-else-if="data">
      <h1>Trả tôn về kho</h1>
      <select v-if="data.orders.length > 1" v-model="code" aria-label="Đơn trả" @change="choose">
        <option v-for="o in data.orders" :key="o.code" :value="o.code">
          {{ o.code }} / {{ o.project }}
        </option>
      </select>
      <p v-else-if="order">{{ order.code }} / {{ order.project }}</p>
      <p v-if="!order">Chưa có đơn đã duyệt phù hợp.</p>
      <form v-if="order && material" @submit.prevent="submit">
        <section>
          <div class="between">
            <b class="text-lg">{{ material.name }}</b>
            <span v-if="lots.length === 1" class="badge info">Lô {{ lot }}</span>
            <select v-else v-model="lot" class="!w-auto !mt-0" aria-label="Lô">
              <option v-for="l in lots" :key="l.lot">{{ l.lot }}</option>
            </select>
          </div>
          <div class="between">
            Đã xuất cho đơn
            <b>{{ num(order.issued) }} m²</b>
          </div>
          <div class="between">
            Định mức
            <b>{{ num(order.planned) }} m²</b>
          </div>
        </section>
        <label>
          Số lượng trả lại
          <span class="control">
            <input v-model="qty" inputmode="decimal" required type="number" step="any" min="0.000001" />
            <span>m²</span>
          </span>
        </label>
        <label>
          Ghi chú
          <input v-model="note" class="input" maxlength="500" />
        </label>
        <div class="estimate" :class="used === null ? 'negative' : 'positive'">
          {{ used === null ? 'Vượt lượng xuất ròng của lô' : 'Thực dùng sau khi trả' }}
          <b>{{ used == null ? '—' : num(used) + ' m²' }}</b>
        </div>
        <button class="btn w-full" :disabled="busy || used == null">
          Xác nhận trả {{ num(qty) }} m²
        </button>
        <p class="text-center">Phiếu {{ reference }}</p>
      </form>
      <button class="link w-full mt-7" @click="logout">Đăng xuất</button>
    </main>
  </div>
</template>
