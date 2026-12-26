import { ref } from 'vue'
export const names = {
  sales: 'Kinh doanh',
  manager: 'Quản lý',
  warehouse: 'Thủ kho',
  admin: 'Quản trị viên',
}
export type Role = keyof typeof names
export interface Staff {
  username: string
  name: string
  role: Role
  permissions: string[]
}
export type Identity = {
  user: Staff | null
  date: string
  demo: boolean
}
export const session = ref<Identity>()
export const can = (permission: string) => session.value?.user?.permissions.includes(permission) ?? false
export const accountsPath = '/quan-tri/nhan-vien'
