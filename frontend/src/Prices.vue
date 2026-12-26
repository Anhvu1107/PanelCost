<script setup lang="ts">
import { computed, ref } from 'vue'
import { can } from './session'
import { useRouter } from 'vue-router'
import { api, cash, day, message } from './api'
interface Row {
  line: number
  sku: string
  unit: string
  expected_unit: string
  price: string
  old: string | null
  day: string
  note: string
  status: string
}
interface Batch {
  id: number
  name: string
  rows: Row[]
}
interface Price {
  sku: string
  name: string
  price: string
  unit: string
  effective_date: string
}
const historyDialog = ref<HTMLDialogElement>()
const history = ref<Price[]>([])
const sku = ref('')
const historyError = ref('')
const loading = ref(false)
const filtered = computed(() => history.value.filter((p) => !sku.value || sku.value === p.sku))
async function showHistory() {
  if (loading.value) return
  loading.value = true
  historyError.value = ''
  history.value = []
  sku.value = ''
  historyDialog.value?.showModal()
  try {
    history.value = await api<Price[]>('/prices')
  } catch (e) {
    historyError.value = message(e)
  } finally {
    loading.value = false
  }
}
const done = ref(false)
const router = useRouter(),
  batch = ref<Batch>(),
  error = ref(''),
  busy = ref(false)
const count = (status: string) => batch.value?.rows.filter((r) => r.status === status).length || 0
const valid = computed(() => count('valid'))
const multipleDates = computed(() => new Set(batch.value?.rows.map((row) => row.day)).size > 1)
async function selectFile(e: Event) {
  const input = e.target as HTMLInputElement,
    file = input.files?.[0]
  if (!file || busy.value) return
  busy.value = true
  error.value = ''
  done.value = false
  batch.value = undefined
  const form = new FormData()
  form.append('file', file)
  try {
    batch.value = await api<Batch>('/prices/preview', form)
  } catch (e) {
    error.value = message(e)
  } finally {
    busy.value = false
    input.value = ''
  }
}
async function confirm() {
  if (!batch.value || busy.value) return
  busy.value = true
  error.value = ''
  try {
    await api('/prices/' + batch.value.id + '/confirm', {})
    if (can('quotes.read')) await router.push('/bao-gia')
    else {
      batch.value = undefined
      done.value = true
    }
  } catch (e) {
    error.value = message(e)
  } finally {
    busy.value = false
  }
}
const unit = (x: string) => (x === 'm2' ? 'm²' : x)
</script>
<template>
  <div class="heading">
    <div>
      <h1>Kiểm tra bảng giá vật tư</h1>
      <p>Đối chiếu mã, quy cách và đơn vị trước khi cập nhật giá mua.</p>
    </div>
    <div class="actions flex-wrap">
      <button class="link" @click="showHistory" :disabled="loading">Lịch sử giá</button>
      <RouterLink v-if="can('quotes.read')" class="btn" to="/bao-gia">Xem đơn bị ảnh hưởng</RouterLink>
    </div>
  </div>
  <dialog ref="historyDialog" class="!w-[min(95vw,770px)]" aria-labelledby="price-title">
    <div class="between">
      <h2 id="price-title">Lịch sử giá vật tư</h2>
      <button class="link" @click="historyDialog?.close()">Đóng</button>
    </div>
    <p v-if="loading" class="mt-4">Đang tải bảng giá…</p>
    <p v-else-if="historyError" role="alert">{{ historyError }}</p>
    <template v-else>
      <label class="block mt-4">
        Mã vật tư
        <select v-model="sku">
          <option value="">Tất cả vật tư</option>
          <option v-for="id in new Set(history.map((p) => p.sku))" :key="id">{{ id }}</option>
        </select>
      </label>
      <div class="tablewrap">
        <table>
          <thead>
            <tr>
              <th>Hiệu lực từ</th>
              <th>Mã vật tư</th>
              <th>Tên vật tư</th>
              <th>Đơn giá</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in filtered" :key="p.sku + p.effective_date">
              <td>{{ day(p.effective_date) }}</td>
              <td>{{ p.sku }}</td>
              <td>{{ p.name }}</td>
              <td>
                <b>{{ cash(p.price) }}/{{ unit(p.unit) }}</b>
              </td>
            </tr>
            <tr v-if="!filtered.length"><td colspan="4">Chưa có bảng giá.</td></tr>
          </tbody>
        </table>
      </div>
    </template>
  </dialog>
  <p v-if="error" role="alert">{{ error }}</p>
  <p v-if="done" class="notice positive mb-4" role="status">Đã áp dụng bảng giá.</p>
  <section class="between file">
    <label class="flex items-center gap-4 cursor-pointer">
      <span class="positive rounded-lg p-4 flex"><i class="icon i2 !text-current"></i></span>
      <span>
        <strong class="text-lg">{{ batch?.name || 'Chọn bảng giá CSV hoặc XLSX' }}</strong>
        <span class="block mt-1 text-[15px]">
          {{
            batch
              ? batch.rows.length +
                ' dòng dữ liệu' +
                (batch.rows[0].status !== 'invalid'
                  ? ' / Hiệu lực dòng đầu ' + day(batch.rows[0].day)
                  : '')
              : 'sku, unit, price_vnd, effective_date'
          }}
        </span>
      </span>
      <input type="file" :disabled="busy" class="sr-only" accept=".csv,.xlsx" @change="selectFile" />
    </label>
    <span class="badge warning">
      {{ busy ? 'Đang xử lý…' : batch ? 'Chờ xác nhận' : 'Chờ chọn tệp' }}
    </span>
  </section>
  <template v-if="batch">
    <section class="listing import">
      <h2>
        {{ valid }} dòng hợp lệ, {{ count('duplicate') }} dòng trùng và
        {{ count('invalid') + count('conflict') }} dòng lỗi
      </h2>
      <div class="tablewrap">
        <table>
          <thead>
            <tr>
              <th>Dòng</th>
              <th>Mã vật tư</th>
              <th>Đơn vị</th>
              <th>Giá cũ</th>
              <th>Giá mới</th>
              <th>Kết quả kiểm tra</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="r in batch.rows"
              :key="r.line"
              :class="{ fault: ['invalid', 'conflict'].includes(r.status) }"
            >
              <td>
                <b>{{ String(r.line).padStart(2, '0') }}</b>
              </td>
              <td>
                {{ r.sku }}
                <small v-if="multipleDates" class="block">
                  {{ r.status === 'invalid' ? r.day : day(r.day) }}
                </small>
              </td>
              <td>{{ unit(r.unit) }}</td>
              <td>
                {{ cash(r.old)
                }}{{ r.expected_unit && r.unit !== r.expected_unit ? '/' + unit(r.expected_unit) : '' }}
              </td>
              <td>
                {{ r.price && Number.isFinite(Number(r.price)) ? cash(r.price) : '—'
                }}{{ r.unit !== r.expected_unit ? '/' + unit(r.unit) : '' }}
              </td>
              <td>
                <span
                  class="badge"
                  :class="
                    r.status === 'valid' ? 'positive' : r.status === 'duplicate' ? 'neutral' : 'negative'
                  "
                >
                  {{ r.note }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
    <div class="banner between apply">
      <div>
        <b>Chỉ cập nhật các dòng đã xác minh</b>
        {{
          count('conflict')
            ? 'Cần xử lý giá xung đột trước khi nhập.'
            : 'Bỏ qua dòng trùng và dòng sai đơn vị.'
        }}
        <br />
        Nhập lại cùng tệp sẽ không tạo thêm phiên bản.
      </div>
      <span v-if="!can('prices.confirm')">Quản lý xác nhận bảng giá</span>
      <button
        v-else
        :disabled="busy || !valid || !!count('conflict')"
        class="btn outline-btn"
        @click="confirm"
      >
        Áp dụng {{ valid }} dòng hợp lệ
      </button>
    </div>
  </template>
</template>
