<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { api, message } from './api'
import { session, names, type Role, type Staff, type Identity } from './session'

interface Account extends Staff {
  active: boolean
  revision: number
  custom: boolean
}
interface Catalog {
  users: Account[]
  presets: Record<Role, string[]>
  labels: Record<string, string>
  requires: Record<string, string>
}

const endpoint = '/admin/users'
const catalog = ref<Catalog>()
const search = ref('')
const statusFilter = ref('')
const notice = ref('')
const error = ref('')
const problem = ref('')
const busy = ref(false)
const form = ref<HTMLDialogElement>()
const confirmation = ref<HTMLDialogElement>()
const selected = ref<Account>()
const draft = reactive({
  username: '',
  name: '',
  role: 'sales' as Role,
  password: '',
  permissions: [] as string[],
})
const groupNames = {
  quotes: 'Báo giá',
  prices: 'Bảng giá vật tư',
  stock: 'Kho vật tư',
  reconciliation: 'Đối chiếu chi phí',
}
const groups = computed(() =>
  Object.entries(groupNames).map(([id, title]) => ({
    title,
    keys: Object.keys(catalog.value?.labels || {}).filter((k) => k.startsWith(id + '.')),
  })),
)
const self = computed(
  () => !!selected.value && selected.value.username === session.value?.user?.username,
)
const promote = computed(() => draft.role === 'admin' && selected.value?.role !== 'admin')
const filtered = computed(() => {
  const term = search.value.trim().toLocaleLowerCase('vi')
  return (
    catalog.value?.users.filter(
      (u) =>
        (!statusFilter.value || statusFilter.value === (u.active ? 'active' : 'locked')) &&
        [u.username, u.name, names[u.role]].some((s) => s.toLocaleLowerCase('vi').includes(term)),
    ) || []
  )
})
const custom = computed(() => {
  const preset = catalog.value?.presets[draft.role] || []
  return preset.length !== draft.permissions.length || preset.some((p) => !draft.permissions.includes(p))
})
function restore() {
  draft.permissions = [...(catalog.value?.presets[draft.role] || [])]
}
function toggle(key: string) {
  const access = new Set(draft.permissions)
  const requires = catalog.value!.requires
  function grant(p: string) {
    if (requires[p]) grant(requires[p])
    access.add(p)
  }
  function remove(p: string) {
    access.delete(p)
    for (const [child, parent] of Object.entries(requires)) if (parent === p) remove(child)
  }
  if (access.has(key)) remove(key)
  else grant(key)
  draft.permissions = [...access]
}
async function load() {
  error.value = ''
  try {
    catalog.value = await api<Catalog>(endpoint)
  } catch (e) {
    error.value = message(e)
  }
}
onMounted(load)

async function open(account?: Account) {
  selected.value = account
  notice.value = problem.value = ''
  Object.assign(draft, {
    username: account?.username || '',
    name: account?.name || '',
    role: account?.role || 'sales',
    password: '',
  })
  if (account) draft.permissions = [...account.permissions]
  else restore()
  await nextTick()
  form.value?.showModal()
}
async function askStatus(account: Account) {
  notice.value = problem.value = ''
  selected.value = account
  await nextTick()
  confirmation.value?.showModal()
}
async function submit(status = false) {
  if (busy.value) return
  const current = selected.value
  busy.value = true
  problem.value = ''
  try {
    const profile = {
      name: draft.name.trim(),
      role: draft.role,
      permissions: custom.value ? draft.permissions : null,
      password: draft.password || undefined,
    }
    const path = current ? endpoint + '/' + current.username : endpoint
    if (status && current) {
      await api(path + '/status', { revision: current.revision, active: !current.active })
      notice.value =
        (current.active ? 'Đã khóa tài khoản ' : 'Đã mở khóa tài khoản ') + current.username + '.'
      confirmation.value?.close()
    } else {
      await api(
        path,
        current ? { ...profile, revision: current.revision } : { ...profile, username: draft.username },
      )
      notice.value = (current ? 'Đã cập nhật tài khoản ' : 'Đã tạo tài khoản ') + draft.username + '.'
      form.value?.close()
      draft.password = ''
      if (self.value) session.value = await api<Identity>('/auth/session')
      if (!current) {
        search.value = ''
        statusFilter.value = ''
      }
    }
    if (session.value?.user) await load()
  } catch (e) {
    problem.value = message(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="heading">
    <div>
      <h1>Quản lý nhân viên</h1>
      <p>Tạo tài khoản, phân quyền và kiểm soát truy cập vào xưởng.</p>
    </div>
    <button class="btn" :disabled="!catalog || busy" @click="open()">＋&nbsp; Tạo tài khoản</button>
  </div>
  <p v-if="error" role="alert">
    {{ error }}
    <button class="link" @click="load">Tải lại</button>
  </p>
  <p v-if="notice" class="notice positive mb-5" role="status">{{ notice }}</p>
  <section v-if="catalog" class="listing staff">
    <div class="between flex-wrap">
      <h2>
        Danh sách nhân viên
        <span class="count">{{ filtered.length }}</span>
      </h2>
      <div class="filters">
        <input
          v-model="search"
          type="search"
          class="input"
          aria-label="Tìm nhân viên"
          placeholder="Tìm tên, tài khoản, vai trò"
        />
        <select v-model="statusFilter" aria-label="Lọc trạng thái">
          <option value="">Tất cả trạng thái</option>
          <option value="active">Đang hoạt động</option>
          <option value="locked">Đã khóa</option>
        </select>
        <button class="link" @click="load">Tải lại</button>
      </div>
    </div>
    <div class="tablewrap">
      <table>
        <thead>
          <tr>
            <th>Nhân viên</th>
            <th>Vai trò</th>
            <th>Quyền nghiệp vụ</th>
            <th>Trạng thái</th>
            <th>Thao tác</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="u in filtered" :key="u.username">
            <td>
              <b>{{ u.name }}</b>
              <span v-if="u.username === session?.user?.username" class="you">Bạn</span>
              <small>{{ u.username }}</small>
            </td>
            <td>{{ names[u.role] }}</td>
            <td>
              {{ u.permissions.length }} / {{ Object.keys(catalog.labels).length }}
              <small :class="{ good: u.custom }">{{ u.custom ? 'Tùy chỉnh' : 'Theo vai trò' }}</small>
            </td>
            <td>
              <span class="badge" :class="u.active ? 'positive' : 'negative'">
                {{ u.active ? 'Hoạt động' : 'Đã khóa' }}
              </span>
            </td>
            <td>
              <div class="tools">
                <button class="link" :disabled="busy" @click="open(u)">Chỉnh sửa</button>
                <button
                  v-if="u.username !== session?.user?.username"
                  class="link"
                  :class="{ bad: u.active }"
                  :disabled="busy"
                  @click="askStatus(u)"
                >
                  {{ u.active ? 'Khóa' : 'Mở khóa' }}
                </button>
              </div>
            </td>
          </tr>
          <tr v-if="!filtered.length"><td colspan="5">Không tìm thấy nhân viên phù hợp.</td></tr>
        </tbody>
      </table>
    </div>
  </section>
  <dialog
    v-if="catalog"
    ref="form"
    class="account-form"
    aria-labelledby="account-title"
    @close="draft.password = ''"
    @cancel="busy && $event.preventDefault()"
  >
    <form @submit.prevent="submit()">
      <div class="between">
        <h2 id="account-title">{{ selected ? 'Chỉnh sửa tài khoản' : 'Tạo tài khoản' }}</h2>
        <button aria-label="Đóng" class="text-2xl" type="button" :disabled="busy" @click="form?.close()">
          ×
        </button>
      </div>
      <div class="fields">
        <label>
          Họ và tên
          <input v-model="draft.name" class="input" required maxlength="120" autocomplete="off" />
        </label>
        <label>
          Tên đăng nhập
          <input
            v-model.trim="draft.username"
            class="input"
            required
            minlength="3"
            maxlength="64"
            :disabled="!!selected"
            pattern="[a-z0-9][a-z0-9_.\-]{2,63}"
            title="Từ 3 đến 64 ký tự, bắt đầu bằng chữ thường hoặc số. Có thể dùng dấu chấm, gạch ngang và gạch dưới."
            placeholder="minh.kho"
            autocomplete="off"
          />
        </label>
        <label>
          Vai trò
          <select v-model="draft.role" :disabled="self" @change="restore">
            <option v-for="(label, id) in names" :key="id" :value="id">{{ label }}</option>
          </select>
        </label>
        <label>
          {{ selected ? 'Mật khẩu mới' : 'Mật khẩu' }}
          <input
            v-model="draft.password"
            class="input"
            type="password"
            autocomplete="new-password"
            minlength="12"
            maxlength="256"
            :required="!selected || promote"
            :placeholder="selected && !promote ? 'Để trống nếu giữ nguyên' : 'Ít nhất 12 ký tự'"
          />
        </label>
      </div>
      <p v-if="draft.role === 'admin'" class="admin-warning warning">
        Quản trị viên luôn được quản lý mọi tài khoản nhân viên.
        {{ promote && selected ? 'Cần đặt mật khẩu mới khi cấp vai trò này.' : '' }}
      </p>
      <div class="between mt-5">
        <h3>
          Quyền nghiệp vụ
          <span class="count">
            {{ draft.permissions.length }} / {{ Object.keys(catalog.labels).length }}
          </span>
        </h3>
        <button type="button" class="link" @click="restore">Khôi phục theo vai trò</button>
      </div>
      <p class="mt-1 mb-4 text-sm">
        Chọn thao tác sẽ bật quyền xem cần thiết. Bỏ quyền xem sẽ tắt các thao tác liên quan.
      </p>
      <div class="grants">
        <div v-for="g in groups" :key="g.title">
          <b>{{ g.title }}</b>
          <label v-for="p in g.keys" :key="p">
            <input type="checkbox" :checked="draft.permissions.includes(p)" @change="toggle(p)" />
            {{ catalog.labels[p] }}
          </label>
        </div>
      </div>
      <p v-if="selected" class="mt-4 text-sm">
        Đổi mật khẩu, vai trò hoặc quyền sẽ kết thúc các phiên đăng nhập của tài khoản này.
      </p>
      <p v-if="problem" role="alert">{{ problem }}</p>
      <div class="actions mt-5 !justify-end">
        <button type="button" class="btn outline-btn" :disabled="busy" @click="form?.close()">
          Hủy
        </button>
        <button class="btn" :disabled="busy || !draft.name.trim()">
          {{ busy ? 'Đang lưu…' : selected ? 'Lưu thay đổi' : 'Tạo tài khoản' }}
        </button>
      </div>
    </form>
  </dialog>
  <dialog ref="confirmation" aria-labelledby="status-title" @cancel="busy && $event.preventDefault()">
    <template v-if="selected">
      <h2 id="status-title">{{ selected.active ? 'Khóa' : 'Mở khóa' }} tài khoản?</h2>
      <p class="my-5 break-words">
        <b>{{ selected.name }} ({{ selected.username }})</b>
        {{
          selected.active
            ? 'sẽ bị đăng xuất trên mọi thiết bị và không thể đăng nhập cho đến khi được mở khóa.'
            : 'có thể đăng nhập lại với các quyền đã cấp.'
        }}
      </p>
      <p v-if="problem" role="alert">{{ problem }}</p>
      <div class="actions !justify-end">
        <button autofocus class="btn outline-btn" :disabled="busy" @click="confirmation?.close()">
          Hủy
        </button>
        <button class="btn" :class="{ danger: selected.active }" :disabled="busy" @click="submit(true)">
          {{ selected.active ? 'Khóa tài khoản' : 'Mở khóa tài khoản' }}
        </button>
      </div>
    </template>
  </dialog>
</template>

<style scoped>
.count,
.you {
  background: #eaf1f4;
  border-radius: 20px;
  padding: 4px 10px;
  font-size: 13px;
  font-weight: 600;
  margin-left: 7px;
  color: var(--pc-secondary);
  vertical-align: middle;
  white-space: nowrap;
}
.you {
  color: var(--pc-info);
  background: var(--pc-info-bg);
  font-size: 12px;
}
.filters,
.tools {
  display: flex;
  align-items: center;
  gap: 16px;
  white-space: nowrap;
}
.filters {
  flex-wrap: wrap;
}
.filters .input {
  width: 260px;
}
.filters .input,
.filters select {
  margin: 0;
  font-size: 14px;
  height: 42px;
}
.filters select {
  width: auto;
}
.staff table {
  text-align: left;
}
.staff td {
  height: 78px;
}
.staff small {
  display: block;
  font-size: 13px;
  color: var(--pc-secondary);
  margin-top: 3px;
}
.staff small.good {
  color: var(--pc-primary);
}
.staff td:first-child {
  white-space: normal;
  overflow-wrap: anywhere;
  min-width: 180px;
  max-width: 300px;
}
.tools {
  gap: 24px;
}
.tools button {
  min-height: 44px;
}
.tools .bad {
  color: var(--pc-negative);
}
.staff tbody tr:hover {
  background: #f6fafb;
}
.admin-warning {
  padding: 9px 12px;
  margin-top: 12px;
  border-radius: 8px;
  font-size: 14px;
}
.danger {
  background: var(--pc-negative);
}
.account-form {
  width: min(770px, 96vw);
  max-height: 94dvh;
}
.fields,
.grants {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px 20px;
}
.fields {
  margin-top: 15px;
}
.fields :disabled {
  background: var(--pc-page);
  color: var(--pc-secondary);
}
.grants {
  grid-template-columns: 1fr 1fr;
  grid-template-rows: auto auto;
  grid-auto-flow: column;
  gap: 12px;
}
.grants > div {
  border: 1px solid var(--pc-line);
  border-radius: 10px;
  padding: 12px 16px;
  font-size: 15px;
}
.grants b {
  display: block;
  margin-bottom: 6px;
}
.grants label {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
  color: var(--pc-ink);
  min-height: 30px;
}
.grants input {
  width: 17px;
  height: 17px;
  accent-color: var(--pc-primary);
  cursor: pointer;
}
@media (max-width: 650px) {
  .fields,
  .grants {
    grid-template-columns: 1fr;
    grid-auto-flow: row;
  }
  .account-form {
    padding: 18px;
  }
  .filters .input {
    width: 100%;
  }
  .filters {
    gap: 10px;
  }
  .staff .tablewrap {
    overflow: visible;
  }
  .staff table,
  .staff tbody {
    display: block;
  }
  .staff thead {
    display: none;
  }
  .staff tbody tr {
    display: grid;
    grid-template-columns: 1fr auto;
    gap: 8px;
    align-items: center;
    padding: 16px 23px;
    border-top: 1px solid var(--pc-line);
  }
  .staff td {
    display: block;
    height: auto;
    padding: 0;
    border: none;
    font-size: 14px;
  }
  .staff td:first-child {
    min-width: 0;
  }
  .staff td:nth-child(2) {
    white-space: normal;
  }
  .staff td:last-child {
    grid-column: 1/-1;
  }
  .staff .badge {
    padding-inline: 10px;
  }
  .tools {
    justify-content: space-between;
  }
}
</style>
