<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { can } from './session'
import { useRoute, useRouter } from 'vue-router'
import { api, message, cash, pct, num } from './api'
import type { Quote } from './types'
const route = useRoute(),
  q = ref<Quote>(),
  error = ref(''),
  busy = ref(false),
  simulation = ref('')
const router = useRouter(),
  reason = ref(''),
  simulating = ref(false)
type RecordItem = {
  user: string
  at: string
  version: number
  before: string
  after: string
  reason: string
}
const audit = ref<RecordItem[]>([])
const checking = ref(false)
let requestId = 0
const path = '/quotes/' + encodeURIComponent(String(route.params.code))
async function load(version = '', locked = '') {
  const current = ++requestId
  checking.value = true
  // A failed or pending trial must never enable approval of the previous quote.
  if (locked) simulating.value = true
  error.value = ''
  try {
    const result = await api<Quote>(
      path +
        (version ? '?version=' + version : '') +
        (locked ? '&locked_m2=' + encodeURIComponent(locked) : ''),
    )
    if (current !== requestId) return
    q.value = result
    simulation.value = locked
    simulating.value = !!locked
    const records = await api<RecordItem[]>(path + '/approvals')
    if (current === requestId) audit.value = records
  } catch (e) {
    if (current === requestId) error.value = message(e)
  } finally {
    if (current === requestId) checking.value = false
  }
}
async function send() {
  if (!q.value || busy.value) return
  busy.value = true
  try {
    await api(path + '/send', { revision: q.value.revision })
    await load()
  } catch (e) {
    error.value = message(e)
  } finally {
    busy.value = false
  }
}
async function approve() {
  if (busy.value || !q.value || checking.value || simulating.value || simulation.value) return
  busy.value = true
  try {
    await api(path + '/approve', {
      reason: reason.value,
      revision: q.value.revision,
      price_id: q.value.impact.price_id,
    })
    if (can('stock.read')) await router.push({ path: '/kho/ton-kho', query: { order: q.value.code } })
    else await load()
  } catch (e) {
    error.value = message(e)
    window.scrollTo(0, 0)
  } finally {
    busy.value = false
  }
}
onMounted(() => load())
</script>
<template>
  <p v-if="error" role="alert">{{ error }}</p>
  <template v-if="q">
    <div class="heading">
      <div>
        <h1>{{ q.code }} {{ q.impact.review ? 'cần duyệt lại' : '· ' + q.project }}</h1>
        <p>
          {{ q.project }},
          {{ q.snapshot.area_m2 ? num(q.snapshot.area_m2) + ' m² panel PU' : 'bản tóm tắt' }}.
          {{ q.sent_at ? 'Đã gửi' : 'Bản nháp' }} phiên bản {{ String(q.version).padStart(2, '0') }}.
        </p>
      </div>
      <RouterLink to="/bao-gia" class="btn">Về tổng quan</RouterLink>
    </div>
    <div v-if="q.impact.verify" class="notice warning">
      Cần xác minh lượng đã chốt và bảng giá trước khi đánh giá.
    </div>
    <template v-else>
      <div class="impact between" :class="q.impact.requires_review ? 'warning' : 'positive'">
        <div>
          <b>
            {{ simulating && !error && !checking ? 'Thử tính · ' : '' }}Tỷ lệ còn lại từ
            {{ pct(q.snapshot.margin_pct) }} đến
            {{ pct(q.impact.margin_pct) }}
          </b>
          Giá tôn từ {{ num(q.sheet_price) }} đến {{ cash(q.impact.unit_price) }}/m². Có
          {{ num(q.impact.exposed) }} m² tôn chưa giữ giá.
        </div>
        <span v-if="q.impact.requires_review" class="badge negative">
          Dưới ngưỡng {{ num(q.target_pct) }}%
        </span>
        <span v-else class="badge bg-white">Đạt ngưỡng</span>
      </div>
      <div class="review">
        <section>
          <h2>Giữ nguyên giá bán {{ cash(q.sale_vnd) }}</h2>
          <div class="tablewrap">
            <table>
              <thead>
                <tr>
                  <th>Khoản mục</th>
                  <th>Khi báo giá</th>
                  <th>Giá mua mới</th>
                </tr>
              </thead>
              <tbody>
                <template v-if="q.inputs">
                  <tr>
                    <td>Tôn hai mặt</td>
                    <td>{{ cash(q.snapshot.sheet_cost_vnd) }}</td>
                    <td>{{ cash(q.impact.steel) }}</td>
                  </tr>
                  <tr>
                    <td>Lõi, keo và công</td>
                    <td>{{ cash(q.impact.other) }}</td>
                    <td>{{ cash(q.impact.other) }}</td>
                  </tr>
                </template>
                <tr v-else><td colspan="3">Bản tóm tắt, chưa có định mức chi tiết.</td></tr>
                <tr>
                  <td>Tổng chi phí trực tiếp</td>
                  <td>{{ cash(q.snapshot.direct_cost_vnd) }}</td>
                  <td>{{ cash(q.impact.direct_cost_vnd) }}</td>
                </tr>
                <tr>
                  <td>Phần còn lại</td>
                  <td>{{ cash(q.snapshot.contribution_vnd) }}</td>
                  <td :class="q.impact.requires_review ? 'warn' : 'good'">
                    {{ cash(q.impact.contribution_vnd) }}
                  </td>
                </tr>
                <tr>
                  <td>Tỷ lệ trên giá bán</td>
                  <td>{{ pct(q.snapshot.margin_pct) }}</td>
                  <td :class="q.impact.requires_review ? 'warn' : 'good'">
                    {{ pct(q.impact.margin_pct) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <p class="mt-7">Chênh lệch chi phí do giá mua</p>
          <div class="between mt-4 text-xl">
            <b>{{ num(q.impact.exposed) }} m² &nbsp;×&nbsp; {{ cash(q.impact.change) }}/m²</b>
            <b class="warn">{{ Number(q.impact.delta) > 0 ? '+' : '' }}{{ cash(q.impact.delta) }}</b>
          </div>
        </section>
        <section>
          <h2>Phương án xử lý</h2>
          <p class="mt-9">Giá bán để đạt ngưỡng {{ num(q.target_pct) }}%</p>
          <b class="good text-[31px] block my-1">{{ cash(q.impact.min_sale_vnd) }}</b>
          <p class="text-[15px]">Làm tròn lên 1.000 đ. Cần tăng {{ cash(q.impact.increase) }}.</p>
          <hr class="my-8" />
          <h3>Nếu giữ giá bán cũ</h3>
          <p class="mt-3 text-[15px] leading-7">
            Quản lý xác nhận lý do và chấp nhận mức {{ pct(q.impact.margin_pct) }} trước khi xưởng nhận
            đơn.
          </p>
          <form
            v-if="can('quotes.approve') && q.impact.active && !simulating && !simulation && !checking"
            class="mt-6"
            @submit.prevent="approve"
          >
            <label>
              Lý do đề xuất
              <input
                v-model.trim="reason"
                maxlength="500"
                class="input !h-[51px]"
                placeholder="Ghi lý do giữ giá"
                :required="q.impact.requires_review"
              />
            </label>
            <button :disabled="busy" class="btn w-full mt-6">Duyệt giữ giá và chuyển kho</button>
          </form>
          <RouterLink
            v-if="can('quotes.write') && q.inputs && q.status !== 'signed'"
            class="btn w-full outline-btn mt-3"
            :to="'/bao-gia/' + q.code + '/sua?version=' + q.version"
          >
            Sửa báo giá
          </RouterLink>
        </section>
      </div>
    </template>
    <section class="actions flex-wrap mt-5">
      <select
        aria-label="Phiên bản"
        class="!w-auto"
        :value="q.version"
        @change="load(($event.target as HTMLSelectElement).value)"
      >
        <option v-for="i in q.latest" :key="i" :value="i">Phiên bản {{ i }}</option>
      </select>
      <button
        v-if="
          can('quotes.send') &&
          q.status === 'draft' &&
          q.version === q.latest &&
          !simulating &&
          !simulation &&
          !checking &&
          !q.impact.verify
        "
        class="btn"
        :disabled="busy"
        @click="send"
      >
        Đánh dấu đã gửi
      </button>
      <RouterLink
        v-if="can('quotes.write') && q.inputs && q.impact.verify && q.status !== 'signed'"
        class="link"
        :to="'/bao-gia/' + q.code + '/sua?version=' + q.version"
      >
        Sửa báo giá
      </RouterLink>
      <form class="flex gap-3 items-end flex-wrap" @submit.prevent="load(String(q.version), simulation)">
        <label>
          Thử chốt giá (m²) · không lưu
          <input
            :value="simulation"
            @input="simulation = ($event.target as HTMLInputElement).value"
            type="number"
            min="0"
            step="any"
            class="input"
          />
        </label>
        <button :disabled="busy || checking" class="btn">Thử tính</button>
        <button
          :disabled="busy || checking"
          class="btn outline-btn"
          type="button"
          @click="load(String(q.version))"
        >
          Giá thực
        </button>
      </form>
    </section>
    <section v-if="audit.length" class="mt-5">
      <h2>Lịch sử duyệt</h2>
      <p v-for="r in audit" :key="r.at">
        {{ r.user }} · {{ new Date(r.at).toLocaleString('vi-VN', { timeZone: 'Asia/Ho_Chi_Minh' }) }} ·
        Bản {{ r.version }} · {{ r.before === 'sent' ? 'Đã gửi' : r.before }} →
        {{ r.after === 'approved' ? 'Đã duyệt' : r.after }} · {{ r.reason }}
      </p>
    </section>
  </template>
</template>
