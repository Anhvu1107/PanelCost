<script setup lang="ts">
import { computed, ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { api, day, num, message } from './api'
import { unit, type Inventory } from './stock'
import { can } from './session'
const route = useRoute()
const log = computed(() => route.path.endsWith('nhat-ky'))
const permittedKinds = (['ISSUE', 'RECEIPT', 'RETURN'] as const).filter((k) =>
  can('stock.' + k.toLowerCase()),
)
const canPost = permittedKinds.length > 0
const data = ref<Inventory>(),
  error = ref(''),
  busy = ref(false),
  dialog = ref<HTMLDialogElement>()
const selected = ref(String(route.query.order || ''))
const lots = computed(() => data.value?.lots || [])
const low = computed(() => lots.value.filter((l) => l.low))
const focus = computed(
  () => lots.value.find((l) => l.sku === data.value?.selected?.sku) || lots.value[0],
)
const order = computed(() => data.value?.selected)
const slip = reactive({
  kind: permittedKinds[0],
  lot: '',
  order: '',
  reference: '',
  quantity: '',
  note: '',
})
const chosen = computed(() => lots.value.find((l) => l.lot === slip.lot))
const kinds = { RECEIPT: 'Nhập kho', ISSUE: 'Xuất kho', RETURN: 'Trả kho' }
const done = ref('')
async function load() {
  error.value = ''
  try {
    data.value = await api<Inventory>(
      '/stock' + (selected.value ? '?order=' + encodeURIComponent(selected.value) : ''),
    )
    slip.order = data.value.selected?.code || ''
    selected.value = slip.order
    if (!slip.lot) slip.lot = lots.value[0]?.lot
  } catch (e) {
    error.value = message(e)
  }
}
async function submit() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await api('/stock/movements', {
      ...slip,
      order: slip.kind === 'RECEIPT' ? null : slip.order,
      key: slip.reference,
      unit: chosen.value?.unit,
    })
    if (slip.kind !== 'RECEIPT') selected.value = slip.order
    done.value = 'Đã ghi phiếu ' + slip.reference
    slip.quantity = ''
    slip.reference = ''
    slip.note = ''
    dialog.value?.close()
    await load()
  } catch (e) {
    error.value = message(e)
  } finally {
    busy.value = false
  }
}
onMounted(load)
</script>
<template>
  <div class="heading">
    <div>
      <h1>Kho vật tư</h1>
      <p>Theo dõi tồn kho theo lô và số lượng còn có thể xuất sau khi giữ vật tư cho các đơn hàng.</p>
    </div>
    <button v-if="canPost" class="btn" @click="dialog?.showModal()">Ghi phiếu kho</button>
    <RouterLink v-else-if="can('prices.preview')" class="btn" to="/vat-tu/nhap-gia">
      Xem bảng giá vật tư
    </RouterLink>
  </div>
  <p v-if="error" role="alert">{{ error }}</p>
  <p v-if="done" role="status" class="notice positive mb-4">{{ done }}</p>
  <template v-if="data">
    <div class="metrics">
      <section>
        Vật tư trong kho
        <b>{{ new Set(lots.map((l) => l.sku)).size }} mã vật tư</b>
        <p>{{ lots.length }} lô đang theo dõi</p>
      </section>
      <section>
        Dưới mức tối thiểu
        <b class="warn">{{ new Set(low.map((l) => l.sku)).size }} mã cần nhập</b>
        <p v-if="low.length">
          {{ low[0].name }} còn {{ num(low[0].available) }} {{ unit(low[0].unit) }}
        </p>
      </section>
      <section v-if="focus">
        {{ focus.name }} có thể xuất
        <b class="good">{{ num(focus.available) }} {{ unit(focus.unit) }}</b>
        <p>
          Tồn {{ num(focus.on_hand) }} {{ unit(focus.unit) }}, đã giữ {{ num(focus.reserved) }}
          {{ unit(focus.unit) }}
        </p>
      </section>
    </div>
    <section class="listing stock">
      <div class="between">
        <h2>
          {{
            log
              ? data.movements.some((m) => !m.time.startsWith(data!.date))
                ? 'Nhật ký kho'
                : 'Nhật ký ngày ' + day(data.date)
              : 'Tồn kho theo lô'
          }}
        </h2>
        <div class="switch">
          <RouterLink :class="{ active: !log }" :to="{ path: '/kho/ton-kho', query: route.query }">
            Tồn kho
          </RouterLink>
          <RouterLink :class="{ active: log }" :to="{ path: '/kho/nhat-ky', query: route.query }">
            Nhật ký kho
          </RouterLink>
        </div>
      </div>
      <div class="tablewrap">
        <table v-if="!log">
          <thead>
            <tr>
              <th>Mã vật tư</th>
              <th>Tên vật tư</th>
              <th>Mã lô</th>
              <th>Tồn kho</th>
              <th>Đã giữ</th>
              <th>Có thể xuất</th>
              <th>Trạng thái</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="l in lots" :key="l.lot" :class="{ low: l.low }">
              <td>
                <b>{{ l.sku }}</b>
              </td>
              <td>{{ l.name }}</td>
              <td>{{ l.lot }}</td>
              <td>{{ num(l.on_hand) }} {{ unit(l.unit) }}</td>
              <td>{{ num(l.reserved) }} {{ unit(l.unit) }}</td>
              <td>
                <b :class="l.low ? 'warn' : 'good'">{{ num(l.available) }} {{ unit(l.unit) }}</b>
              </td>
              <td :title="'Tối thiểu ' + num(l.minimum) + ' ' + unit(l.unit)">
                <span class="badge" :class="l.low ? 'warning' : 'positive'">
                  {{ l.low ? 'Cần nhập' : 'Đủ hàng' }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
        <table v-else class="journal">
          <thead>
            <tr>
              <th>Giờ</th>
              <th>Số phiếu</th>
              <th>Mã vật tư</th>
              <th>Mã lô</th>
              <th>Tham chiếu</th>
              <th>Số lượng</th>
              <th>Nghiệp vụ</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="m in data.movements" :key="m.reference">
              <td>
                {{ m.time.startsWith(data.date) ? '' : day(m.time.slice(0, 10)) + ' '
                }}{{ m.time.slice(11, 16) }}
              </td>
              <td>
                <b>{{ m.reference }}</b>
              </td>
              <td>{{ m.sku }}</td>
              <td>{{ m.lot }}</td>
              <td>{{ m.order || 'Mua hàng' }}</td>
              <td>
                <b :class="{ good: m.kind !== 'ISSUE' }">
                  {{ m.kind === 'ISSUE' ? '−' : '+' }}{{ num(m.quantity) }} {{ unit(m.unit) }}
                </b>
              </td>
              <td>
                <span
                  class="badge"
                  :class="m.kind === 'ISSUE' ? 'neutral' : m.kind === 'RETURN' ? 'info' : 'positive'"
                >
                  {{ kinds[m.kind] }}
                </span>
              </td>
            </tr>
            <tr v-if="!data.movements.length"><td colspan="7">Chưa có phiếu kho.</td></tr>
          </tbody>
        </table>
      </div>
    </section>
    <div v-if="order" class="banner between">
      <div>
        <b>{{ order.code }} &nbsp; / &nbsp; {{ order.project }}</b>
        Đã xuất {{ num(order.issued) }} m² tôn, nhận trả {{ num(order.returned) }} m². Thực dùng
        {{ num(order.used) }} m²
        <span v-if="Number(order.excess) > 0">, vượt định mức {{ num(order.excess) }} m²</span>
        .
      </div>
      <span v-if="!can('reconciliation.read')">Định mức {{ num(order.planned) }} m²</span>
      <RouterLink v-else class="btn outline-btn" :to="'/don-hang/' + order.code + '/doi-chieu'">
        Đối chiếu {{ order.code }} &nbsp; ›
      </RouterLink>
    </div>
    <label v-if="data.orders.length > 1" class="mt-5 block">
      Đơn hàng
      <select v-model="selected" @change="load">
        <option v-for="o in data.orders" :key="o.code" :value="o.code">
          {{ o.code }} / {{ o.project }}
        </option>
      </select>
    </label>
    <dialog v-if="canPost" ref="dialog">
      <form class="grid gap-3" @submit.prevent="submit">
        <h2>Ghi phiếu kho</h2>
        <label>
          Nghiệp vụ
          <select v-model="slip.kind">
            <option v-for="key in permittedKinds" :key="key" :value="key">{{ kinds[key] }}</option>
          </select>
        </label>
        <label>
          Số phiếu
          <input
            v-model.trim="slip.reference"
            class="input"
            required
            placeholder="PX-031"
            pattern="[A-Z0-9\-]{2,60}"
          />
        </label>
        <label v-if="slip.kind !== 'RECEIPT'">
          Đơn xuất / trả
          <select v-model="slip.order" required>
            <option v-for="o in data.orders" :key="o.code" :value="o.code">
              {{ o.code }} / {{ o.project }}
            </option>
          </select>
        </label>
        <label>
          Lô vật tư
          <select v-model="slip.lot">
            <option v-for="l in lots" :key="l.lot" :value="l.lot">{{ l.lot }} / {{ l.name }}</option>
          </select>
        </label>
        <label>
          Số lượng ({{ unit(chosen?.unit || '') }})
          <input
            v-model="slip.quantity"
            type="number"
            step="any"
            required
            min="0.000001"
            class="input"
          />
        </label>
        <label>
          Ghi chú
          <input v-model="slip.note" class="input" maxlength="500" />
        </label>
        <p v-if="error" role="alert">{{ error }}</p>
        <div class="actions">
          <button type="button" @click="dialog?.close()">Hủy</button>
          <button class="btn" :disabled="busy">Xác nhận phiếu</button>
        </div>
      </form>
    </dialog>
  </template>
</template>
