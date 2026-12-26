<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { api, message, cash, pct, day, num } from './api'
import { can } from './session'
import type { Summary } from './types'
const router = useRouter(),
  data = ref<Summary>(),
  error = ref('')
onMounted(async () => {
  try {
    data.value = await api<Summary>('/quotes')
  } catch (e) {
    error.value = message(e)
  }
})
const waiting = computed(
  () => data.value?.quotes.filter((q) => q.status === 'sent' && q.valid_until >= data.value!.date) || [],
)
const onlyReview = ref(false)
const visibleQuotes = computed(
  () => data.value?.quotes.filter((q) => !onlyReview.value || q.impact.review) ?? [],
)
const effective = computed(
  () => data.value?.quotes.find((q) => q.impact.effective_date)?.impact.effective_date,
)
const targets = computed(() => new Set(waiting.value.map((q) => Number(q.target_pct))))
const priority = computed(
  () =>
    waiting.value
      .filter((q) => q.impact.review)
      .sort((a, b) => Number(b.impact.delta) - Number(a.impact.delta))[0],
)
function status(q: Summary['quotes'][number]) {
  if (q.status !== 'sent')
    return [
      'neutral',
      ({ draft: 'Bản nháp', signed: 'Đã ký', approved: 'Đã duyệt' } as Record<string, string>)[q.status],
    ]
  if (!q.impact.active) return ['neutral', 'Hết hiệu lực']
  if (q.impact.verify) return ['negative', 'Cần xác minh']
  if (q.impact.review) return ['warning', 'Cần duyệt']
  return Number(q.impact.exposed) === 0 ? ['info', 'Đã giữ giá'] : ['positive', 'Đạt ngưỡng']
}
</script>
<template>
  <p v-if="error" role="alert">{{ error }}</p>
  <template v-else-if="data">
    <div class="heading">
      <div>
        <h1>Báo giá cần xem lại</h1>
        <p>
          <template v-if="effective">Bảng giá tôn có hiệu lực từ {{ day(effective) }}.</template>
          <template v-if="targets.size === 1">
            Xưởng đặt ngưỡng {{ num(waiting[0].target_pct) }}% cho các báo giá đang mở.
          </template>
          <template v-else-if="targets.size > 1">Mỗi báo giá dùng ngưỡng của phiên bản đã gửi.</template>
        </p>
      </div>
      <RouterLink v-if="can('quotes.write')" class="btn" to="/bao-gia/tao">
        ＋&nbsp; Tạo báo giá
      </RouterLink>
    </div>
    <div class="metrics">
      <section>
        Đang chờ khách xác nhận
        <b>{{ waiting.length }} báo giá</b>
        <p>Cùng sử dụng tôn 0,45 mm</p>
      </section>
      <section>
        Cần quản lý duyệt lại
        <b class="warn">{{ data.review_count }} báo giá</b>
        <p>Biên dự kiến thấp hơn ngưỡng duyệt</p>
      </section>
      <section>
        Chi phí tăng ở {{ data.review_count }} đơn cần duyệt
        <b class="bad">{{ cash(data.total_delta) }}</b>
        <p>Chỉ tính lượng chưa giữ giá</p>
      </section>
    </div>
    <section class="listing">
      <div class="between">
        <h2>Ảnh hưởng của bảng giá mới</h2>
        <div class="actions flex-wrap">
          <button
            type="button"
            class="link"
            :aria-pressed="onlyReview"
            @click="onlyReview = !onlyReview"
          >
            {{ onlyReview ? 'Xem tất cả' : 'Chỉ xem đơn cần duyệt' }}
          </button>
          <span class="badge neutral">Tôn 0,45 mm</span>
        </div>
      </div>
      <div class="tablewrap">
        <table>
          <thead>
            <tr>
              <th>Mã đơn</th>
              <th>Công trình</th>
              <th>Giá bán</th>
              <th>Biên cũ</th>
              <th>Biên mới</th>
              <th>Chi phí tăng</th>
              <th>Trạng thái</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="q in visibleQuotes"
              :key="q.code"
              :class="{ priority: q === priority }"
              @click="router.push('/bao-gia/' + q.code + '/duyet')"
            >
              <td>
                <RouterLink @click.stop :to="'/bao-gia/' + q.code + '/duyet'">
                  <b>{{ q.code }}</b>
                </RouterLink>
              </td>
              <td>{{ q.project }}</td>
              <td>{{ cash(q.sale_vnd) }}</td>
              <td>{{ pct(q.snapshot.margin_pct) }}</td>
              <td :class="q.impact.review ? 'warn' : 'good'">{{ pct(q.impact.margin_pct) }}</td>
              <td>{{ cash(q.impact.delta) }}</td>
              <td>
                <span class="badge" :class="status(q)[0]">{{ status(q)[1] }}</span>
              </td>
            </tr>
            <tr v-if="!visibleQuotes.length">
              <td colspan="7">
                {{ onlyReview ? 'Không có báo giá nào cần duyệt.' : 'Chưa có báo giá.' }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
    <div v-if="priority" class="banner between">
      <div>
        <b>Ưu tiên {{ priority.code }}</b>
        Giá tôn thay đổi {{ cash(priority.impact.change) }}/m². Đơn này có mức tăng chi phí lớn nhất
        trong nhóm cần duyệt.
      </div>
      <RouterLink class="btn outline-btn" :to="'/bao-gia/' + priority.code + '/duyet'">
        Xem {{ priority.code }} &nbsp; ›
      </RouterLink>
    </div>
  </template>
  <p v-else>Đang tải…</p>
</template>
