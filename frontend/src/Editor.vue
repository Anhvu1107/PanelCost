<script setup lang="ts">
import { reactive, ref, watch, onMounted } from 'vue'
import { api, cash, message, num, pct } from './api'
import { useRoute, useRouter } from 'vue-router'
import type { Quote } from './types'
import NumberField from './NumberField.vue'
const sample: Record<string, string> = {
  panels: '50',
  length_mm: '2000',
  width_mm: '1000',
  waste_pct: '5',
  sheet_price_vnd_m2: '80000',
  core_price_vnd_m2: '65000',
  glue_vnd: '700000',
  labor_vnd: '1500000',
  sale_vnd: '30000000',
  target_pct: '12',
}
const form = reactive({ ...sample })
const fields = [
  ['panels', 'Số tấm', 'tấm'],
  ['length_mm', 'Chiều dài', 'mm'],
  ['width_mm', 'Chiều rộng', 'mm'],
  ['waste_pct', 'Phần chừa', '%'],
]
const costs = [
  ['sheet_price_vnd_m2', 'Tôn hai mặt', 'sheet_cost_vnd', 'sheet_m2'],
  ['core_price_vnd_m2', 'Lõi PU', 'core_cost_vnd', 'area_m2'],
  ['glue_vnd', 'Keo và phụ liệu', 'glue_vnd', '1 lô'],
  ['labor_vnd', 'Nhân công', 'labor_vnd', '1 đơn'],
]
type Result = Record<string, string> & { requires_review: boolean }
const result = ref<Result>()
const busy = ref(false),
  dirty = ref(false),
  error = ref('')
let revision = 0
watch(
  form,
  () => {
    revision++
    dirty.value = true
    error.value = ''
    result.value = undefined
  },
  { flush: 'sync' },
)
function payload() {
  return {
    ...form,
    panels: Number(form.panels),
    length_mm: Number(form.length_mm),
    width_mm: Number(form.width_mm),
  }
}
async function preview() {
  if (busy.value) return
  const current = revision
  busy.value = true
  error.value = ''
  try {
    const data = await api<Result>('/quotes/preview', payload())
    if (current === revision) {
      result.value = data
      dirty.value = false
    }
  } catch (e) {
    if (current === revision) {
      error.value = message(e)
      for (const [key, label] of [
        ...fields,
        ...costs,
        ['sale_vnd', 'Giá bán'],
        ['target_pct', 'Ngưỡng'],
      ])
        error.value = error.value.replaceAll(key, label)
    }
  } finally {
    busy.value = false
  }
}
function reset() {
  Object.assign(form, sample)
  preview()
}
const route = useRoute(),
  router = useRouter()
const original = ref<Quote>(),
  code = ref(''),
  project = ref('Kho lạnh An Phú'),
  customer = ref(''),
  locked = ref('0'),
  documentRef = ref(''),
  expiry = ref('')
const dialog = ref<HTMLDialogElement>()
onMounted(async () => {
  if (route.params.code) {
    try {
      const q = await api<Quote>(
        '/quotes/' +
          encodeURIComponent(String(route.params.code)) +
          (route.query.version ? '?version=' + route.query.version : ''),
      )
      if (!q.inputs) throw new Error('Bản tóm tắt chưa có chi tiết.')
      original.value = q
      code.value = q.code
      project.value = q.project
      customer.value = q.customer || ''
      locked.value = q.locked_m2 ?? ''
      documentRef.value = q.lock_ref || ''
      expiry.value = q.valid_until
      for (const [key, value] of Object.entries(q.inputs)) form[key] = String(value)
    } catch (e) {
      error.value = message(e)
      return
    }
  }
  await preview()
})
async function save() {
  if (!result.value || busy.value) return
  busy.value = true
  error.value = ''
  const q = original.value
  const data = {
    inputs: payload(),
    locked_m2: locked.value || null,
    lock_ref: documentRef.value || null,
    valid_until: expiry.value || undefined,
  }
  try {
    const saved = await api<Quote>(
      q ? '/quotes/' + q.code + '/versions' : '/quotes',
      q
        ? { ...data, revision: q.revision }
        : { ...data, code: code.value, project: project.value, customer: customer.value || null },
    )
    dialog.value?.close()
    await router.push('/bao-gia/' + saved.code + '/duyet')
  } catch (e) {
    error.value = message(e)
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <form @submit.prevent="preview">
    <div class="heading">
      <div>
        <h1>Lập báo giá {{ original?.code || '' }}</h1>
        <p>
          {{ project }}, phiên bản {{ String(original?.version || 1).padStart(2, '0') }}. Giá chưa bao
          gồm VAT.
        </p>
      </div>
      <div class="actions">
        <button type="button" class="link" :disabled="busy" @click="reset">Khôi phục mẫu</button>
        <button :class="dirty || !result ? 'btn' : 'link'" :disabled="busy">
          {{ busy ? 'Đang tính…' : 'Tính báo giá' }}
        </button>
        <button v-if="result" type="button" class="btn" :disabled="busy" @click="dialog?.showModal()">
          Lưu và xem tác động
        </button>
      </div>
    </div>
    <p v-if="error" role="alert">{{ error }}</p>
    <div class="editor">
      <div class="stack">
        <section class="spec">
          <h2>Quy cách panel</h2>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-5 mt-6">
            <label>
              Dòng sản phẩm
              <select>
                <option>Panel PU 100 mm</option>
              </select>
            </label>
            <label>
              Hai mặt tôn
              <select>
                <option>Tôn 0,45 mm</option>
              </select>
            </label>
          </div>
          <div class="grid grid-cols-2 xl:grid-cols-4 gap-5 mt-7">
            <NumberField
              v-for="[key, label, unit] in fields"
              :key="key"
              v-model="form[key]"
              :name="key"
              :label="label"
              :unit="unit"
            />
          </div>
        </section>
        <section class="cost">
          <div class="between">
            <h2>Định mức vật tư và công</h2>
            <span class="badge info">
              {{ result ? num(result.area_m2) + ' m² panel' : 'Cần tính lại' }}
            </span>
          </div>
          <div class="tablewrap">
            <table>
              <thead>
                <tr>
                  <th>Khoản mục</th>
                  <th>Số lượng</th>
                  <th>Đơn giá</th>
                  <th>Thành tiền</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="([key, label, total, size], i) in costs" :key="key">
                  <td>
                    <strong>{{ label }}</strong>
                  </td>
                  <td>{{ i > 1 ? size : result ? num(result[size]) + ' m²' : '—' }}</td>
                  <td>
                    <NumberField
                      v-model="form[key]"
                      compact
                      :name="key"
                      :label="'Đơn giá ' + label"
                      unit="đ"
                    />
                  </td>
                  <td>{{ cash(result?.[total]) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="between total">
            Tổng chi phí trực tiếp
            <strong>{{ cash(result?.direct_cost_vnd) }}</strong>
          </div>
        </section>
      </div>
      <div class="stack">
        <section class="sale">
          <h2>Giá bán dự kiến</h2>
          <NumberField
            v-model="form.sale_vnd"
            name="sale_vnd"
            label="Giá bán cả đơn"
            unit="đ"
            class="mt-6 block"
          />
          <NumberField
            v-model="form.target_pct"
            name="target_pct"
            label="Ngưỡng cần duyệt"
            unit="%"
            class="mt-7 block"
          />
          <hr class="my-7" />
          <div class="between" title="Phần còn lại sau chi phí trực tiếp">
            Phần còn lại
            <strong>{{ cash(result?.contribution_vnd) }}</strong>
          </div>
          <div class="between mt-5">
            Tỷ lệ trên giá bán
            <strong :class="result?.requires_review ? 'bad' : 'good'">
              {{ pct(result?.margin_pct) }}
            </strong>
          </div>
          <div
            v-if="result"
            class="notice mt-8"
            :class="result.requires_review ? 'warning' : 'positive'"
          >
            <b>{{ result.requires_review ? 'Cần duyệt' : 'Đạt ngưỡng' }}</b>
            <p v-if="result.requires_review">
              Biên thực dưới {{ num(form.target_pct) }}%. Giá đề xuất {{ cash(result.min_sale_vnd) }}.
            </p>
            <p v-else>
              Cần {{ num(result.sheet_m2) }} m² tôn, đã tính phần chừa {{ num(form.waste_pct) }}%. Giá đề
              xuất {{ cash(result.min_sale_vnd) }}.
            </p>
          </div>
          <p v-else class="mt-8">
            {{ dirty ? 'Dữ liệu đã đổi. Cần tính lại.' : busy ? 'Đang tính…' : 'Vui lòng tính lại.' }}
          </p>
        </section>
        <section class="note">
          <h3>Lưu phiên bản khi gửi</h3>
          <p>
            Giữ lại đơn giá và định mức ở ngày báo. Khi giá thay đổi, quản lý duyệt riêng trước khi gửi
            bản mới cho khách.
          </p>
        </section>
      </div>
    </div>
  </form>
  <dialog ref="dialog">
    <form class="grid gap-4" @submit.prevent="save">
      <h2>{{ original ? 'Tạo phiên bản mới' : 'Lưu báo giá' }}</h2>
      <template v-if="!original">
        <label>
          Mã báo giá
          <input
            v-model.trim="code"
            required
            pattern="[A-Z0-9][A-Z0-9\-]{1,31}"
            class="input"
            placeholder="PC-006"
          />
        </label>
        <label>
          Công trình
          <input v-model.trim="project" required class="input" />
        </label>
        <label>
          Khách hàng
          <input v-model.trim="customer" class="input" />
        </label>
      </template>
      <label>
        Hiệu lực đến (mặc định 30 ngày)
        <input v-model="expiry" type="date" class="input" />
      </label>
      <label>
        Đã chốt giá (m²), bỏ trống nếu chưa biết
        <input
          :value="locked"
          @input="locked = ($event.target as HTMLInputElement).value"
          class="input"
          type="number"
          min="0"
          step="any"
        />
      </label>
      <label v-if="Number(locked) > 0">
        Chứng từ chốt giá
        <input v-model.trim="documentRef" required class="input" />
      </label>
      <p v-if="error" role="alert">{{ error }}</p>
      <div class="actions">
        <button type="button" @click="dialog?.close()">Hủy</button>
        <button class="btn" :disabled="busy">Xác nhận lưu</button>
      </div>
    </form>
  </dialog>
</template>
