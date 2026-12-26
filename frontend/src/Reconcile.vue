<script setup lang="ts">
import { onMounted, ref, computed } from 'vue'
import { useRoute } from 'vue-router'
import { api, num, pct, cash, message } from './api'
import { can } from './session'
import { unit, type Slip } from './stock'
interface Report {
  code: string
  project: string
  area: string
  sale: string
  planned: string
  base_price: string
  revision: number
  status: 'pending' | 'ready'
  reason: string
  can_confirm: boolean
  movement_ids: number[]
  new_references?: string[]
  movements: Pick<Slip, 'reference' | 'kind' | 'lot' | 'sku' | 'unit' | 'quantity'>[]
  initial: string
  actual: string
  actual_price: string
  delta: string
  change_pct: string | null
  price_part: string
  usage_part: string
  excess: string
  unit_change: string
  used: string
  margin_pct: string
  contribution_vnd: string
  reference: string
  confirmed_by: string
}
const route = useRoute(),
  busy = ref(false),
  error = ref(''),
  data = ref<Report>(),
  reference = ref(''),
  price = ref(''),
  confirmed = ref(false)
const details = ref<HTMLDialogElement>()
const source = ref<Slip>()
const receiptError = ref('')
let receiptRequest = 0
async function showSlip(reference: string) {
  const current = ++receiptRequest
  source.value = undefined
  receiptError.value = ''
  details.value?.showModal()
  try {
    const result = await api<Slip>('/stock/movements/' + encodeURIComponent(reference))
    if (current === receiptRequest) source.value = result
  } catch (e) {
    if (current === receiptRequest) receiptError.value = message(e)
  }
}
const path = '/orders/' + encodeURIComponent(String(route.params.code)) + '/reconciliation'
const max = computed(() =>
  Math.max(Math.abs(Number(data.value?.price_part)), Math.abs(Number(data.value?.usage_part)), 1),
)
const width = (n: string) => (Math.abs(Number(n)) / max.value) * 100 + '%'
async function load(confirm = false) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    data.value = await api<Report>(
      path,
      confirm
        ? {
            reference: reference.value,
            actual_price: price.value,
            revision: data.value?.revision,
            movement_ids: data.value?.movement_ids,
            confirmed: confirmed.value,
          }
        : undefined,
    )
  } catch (e) {
    error.value = message(e)
  } finally {
    busy.value = false
  }
}
onMounted(() => load())
</script>
<template>
  <p v-if="error" role="alert">{{ error }}</p>
  <dialog ref="details" aria-labelledby="slip-title">
    <div class="between">
      <h2 id="slip-title">Phiếu kho {{ source?.reference }}</h2>
      <button class="link" @click="details?.close()">Đóng</button>
    </div>
    <p role="alert" v-if="receiptError">{{ receiptError }}</p>
    <p v-else-if="!source" class="mt-5">Đang tải phiếu…</p>
    <dl v-else class="grid gap-3 mt-5">
      <div class="between">
        <dt>Mã đơn</dt>
        <dd>
          <b>{{ source.order }}</b>
        </dd>
      </div>
      <div class="between">
        <dt>Vật tư / Lô</dt>
        <dd>
          <b>{{ source.sku }} / {{ source.lot }}</b>
        </dd>
      </div>
      <div class="between">
        <dt>{{ source.kind === 'ISSUE' ? 'Xuất kho' : 'Trả lại kho' }}</dt>
        <dd>
          <b>{{ num(source.quantity) }} {{ unit(source.unit) }}</b>
        </dd>
      </div>
      <div class="between">
        <dt>Tồn sau phiếu</dt>
        <dd>
          <b>{{ num(source.on_hand) }} {{ unit(source.unit) }}</b>
        </dd>
      </div>
      <div class="between">
        <dt>Người ghi</dt>
        <dd>
          <b>{{ source.username }}</b>
        </dd>
      </div>
      <div class="between">
        <dt>Thời điểm</dt>
        <dd>{{ new Date(source.time).toLocaleString('vi-VN', { timeZone: 'Asia/Ho_Chi_Minh' }) }}</dd>
      </div>
      <div v-if="source.note" class="border-t pt-3 break-words">
        <dt>Ghi chú</dt>
        <dd>{{ source.note }}</dd>
      </div>
    </dl>
  </dialog>
  <div v-if="data" class="report">
    <div class="heading">
      <div>
        <h1>
          {{
            data.status === 'ready' && Number(data.delta) > 0
              ? 'Vì sao ' + data.code + ' vượt dự toán?'
              : 'Đối chiếu chi phí ' + data.code
          }}
        </h1>
        <p>
          {{ data.project }}. {{ data.area ? num(data.area) + ' m² panel, ' : '' }}giá bán
          {{ cash(data.sale) }}.
        </p>
      </div>
      <RouterLink class="btn" to="/bao-gia">Về tổng quan</RouterLink>
    </div>
    <template v-if="data.status === 'pending'">
      <div class="notice warning">
        <b>Chờ đối chiếu</b>
        <p>{{ data.reason }}</p>
        <div v-if="can('stock.read') && data.new_references?.length" class="flex flex-wrap gap-3 mt-3">
          Phiếu phát sinh
          <button
            v-for="refNo in data.new_references"
            :key="refNo"
            class="link"
            @click="showSlip(refNo)"
          >
            {{ refNo }}
          </button>
        </div>
      </div>
      <section v-if="data.movements.length" class="mt-6">
        <h2>Phiếu tôn cần kiểm tra</h2>
        <div v-for="m in data.movements" :key="m.reference" class="between my-4">
          <span>
            <button v-if="can('stock.read')" class="link !text-base" @click="showSlip(m.reference)">
              {{ m.reference }}
            </button>
            <template v-else>{{ m.reference }}</template>
            / {{ m.kind === 'ISSUE' ? 'Xuất tôn' : 'Trả lại kho' }}
          </span>
          · {{ m.lot }}
          <b>{{ num(m.quantity) }} m²</b>
        </div>
      </section>
      <section v-if="data.can_confirm && can('reconciliation.confirm')" class="mt-6">
        <form class="grid gap-5 max-w-xl" @submit.prevent="load(true)">
          <h2>Xác nhận chứng từ</h2>
          <label>
            Mã chứng từ mua
            <input v-model.trim="reference" required maxlength="100" class="input" />
          </label>
          <label>
            Đơn giá mua thực tế (đ/m²)
            <input v-model="price" type="number" min="0.000001" step="any" required class="input" />
          </label>
          <label class="flex gap-3 items-center">
            <input v-model="confirmed" type="checkbox" class="!w-auto" required />
            Đủ phiếu xuất và trả, tôn mua cùng một giá, chi phí ngoài tôn giữ nguyên.
          </label>
          <button class="btn" :disabled="busy">Xác nhận đối chiếu</button>
        </form>
      </section>
      <RouterLink
        v-if="can('stock.read')"
        class="btn outline-btn mt-6"
        :to="'/kho/ton-kho?order=' + data.code"
      >
        Xem kho vật tư
      </RouterLink>
    </template>
    <template v-else>
      <div class="metrics">
        <section>
          Dự toán ban đầu
          <b>{{ cash(data.initial) }}</b>
          <p>{{ num(data.planned) }} m² tôn ở giá {{ cash(data.base_price) }}/m²</p>
        </section>
        <section>
          Chi phí trực tiếp thực tế
          <b>{{ cash(data.actual) }}</b>
          <p>{{ num(data.used) }} m² tôn ở giá {{ cash(data.actual_price) }}/m²</p>
        </section>
        <section>
          {{ Number(data.delta) > 0 ? 'Vượt dự toán' : 'Chênh lệch dự toán' }}
          <b :class="Number(data.delta) > 0 ? 'warn' : 'good'">{{ cash(data.delta) }}</b>
          <p>{{ Number(data.delta) > 0 ? 'Tăng ' : '' }}{{ pct(data.change_pct) }} so với dự toán</p>
        </section>
      </div>
      <section class="breakdown">
        <div class="between">
          <h2>
            {{
              Number(data.price_part) > 0 && Number(data.usage_part) > 0
                ? 'Hai nguyên nhân làm tăng chi phí'
                : 'Chênh lệch theo giá và lượng'
            }}
          </h2>
          <span class="text-sm">Đơn vị tính bằng đồng</span>
        </div>
        <div class="bar">
          <div>
            <h3>{{ Number(data.unit_change) > 0 ? 'Giá tôn tăng' : 'Đơn giá tôn' }}</h3>
            <p>{{ num(data.planned) }} m² × {{ cash(data.unit_change) }}/m²</p>
          </div>
          <div><div :style="{ width: width(data.price_part) }"></div></div>
          <b>{{ cash(data.price_part) }}</b>
        </div>
        <div class="bar">
          <div>
            <h3>{{ Number(data.excess) > 0 ? 'Dùng thêm tôn' : 'Lượng tôn thay đổi' }}</h3>
            <p>{{ num(data.excess) }} m² × {{ cash(data.actual_price) }}/m²</p>
          </div>
          <div><div :style="{ width: width(data.usage_part) }"></div></div>
          <b>{{ cash(data.usage_part) }}</b>
        </div>
      </section>
      <div class="outcome">
        <section>
          <h2>Phiếu kho của đơn hàng</h2>
          <div v-for="m in data.movements" :key="m.reference" class="between mt-6">
            <span>
              <button v-if="can('stock.read')" class="link !text-base" @click="showSlip(m.reference)">
                {{ m.reference }}
              </button>
              <template v-else>{{ m.reference }}</template>
              / {{ m.kind === 'ISSUE' ? 'Xuất tôn' : 'Trả lại kho' }}
            </span>
            <b>{{ num(m.quantity) }} m²</b>
          </div>
          <hr class="my-5" />
          <div class="between text-lg">
            Thực dùng
            <b class="good">{{ num(data.used) }} m²</b>
          </div>
        </section>
        <section class="balance">
          <h3>Còn lại sau chi phí trực tiếp</h3>
          <div class="between my-4">
            <b>{{ cash(data.contribution_vnd) }}</b>
            <b>{{ pct(data.margin_pct) }}</b>
          </div>
          <p>
            {{
              Number(data.excess) > 0
                ? 'Xác minh vì sao xưởng dùng thêm ' +
                  num(data.excess) +
                  ' m² trước khi thay đổi định mức của đơn sau.'
                : 'Kiểm tra lượng thực dùng trước khi thay đổi định mức.'
            }}
          </p>
          <small>Chưa trừ chi phí chung của xưởng.</small>
        </section>
      </div>
      <p class="mt-10">Chứng từ {{ data.reference }} · Người xác nhận {{ data.confirmed_by }}</p>
    </template>
  </div>
</template>
