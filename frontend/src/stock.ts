export type Lot = {
  sku: string
  lot: string
  unit: string
  name: string
  on_hand: string
  reserved: string
  available: string
  low: boolean
  minimum: string
}
export type Slip = {
  reference: string
  sku: string
  kind: 'ISSUE' | 'RECEIPT' | 'RETURN'
  time: string
  order: string | null
  quantity: string
  unit: string
  lot: string
  used: string | null
  on_hand: string
  username: string
  note: string
}
export type Order = {
  code: string
  project: string
  sku: string
  issued: string
  returned: string
  used: string
  excess: string
  planned: string
}
export type Inventory = {
  lots: Lot[]
  orders: Order[]
  selected: Order | null
  date: string
  movements: Slip[]
}
export function unit(value: string) {
  return value === 'm2' ? 'm²' : value
}
export function newRef(prefix: string) {
  return prefix + '-' + crypto.randomUUID().slice(0, 10).toUpperCase()
}
