import { session } from './session'
export const num = (x: unknown, d = 0) =>
  x == null
    ? '—'
    : Number(x).toLocaleString('vi-VN', { minimumFractionDigits: d, maximumFractionDigits: d || 6 })
export const cash = (x: unknown) => (x == null ? '—' : num(x) + ' đ')
export const pct = (x: unknown) => (x == null ? '—' : num(x, 2) + '%')
export const day = (x: string) => x.split('-').reverse().join('/')
export const message = (e: unknown) => (e instanceof Error ? e.message : 'Có lỗi, vui lòng thử lại.')
export async function api<T>(path: string, body?: unknown): Promise<T> {
  let r: Response
  try {
    r = await fetch('/api/v1' + path, {
      method: body === undefined ? 'GET' : 'POST',
      headers: body instanceof FormData ? {} : { 'Content-Type': 'application/json' },
      body: body instanceof FormData ? body : JSON.stringify(body),
      signal: AbortSignal.timeout(15000),
    })
  } catch {
    throw new Error('Không kết nối được API. Kiểm tra mạng và thử lại.')
  }
  const data = await r.json().catch(() => null)
  if (r.status === 401 && session.value) session.value = { ...session.value, user: null }
  if (!r.ok || !data) {
    const detail = data?.detail
    throw new Error(
      Array.isArray(detail)
        ? detail.map((err) => err.loc.at(-1) + ' không hợp lệ').join(' · ')
        : detail || 'Không kết nối được API. Vui lòng thử lại.',
    )
  }
  return data
}
