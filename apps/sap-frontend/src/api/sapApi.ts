import type {
  Material,
  Inventory,
  Vendor,
  PurchaseOrder,
  CostCenter,
  PaginatedResponse,
} from '../types'

const BASE = '/api'

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText)
    throw new Error(`API error ${res.status}: ${text}`)
  }
  return res.json() as Promise<T>
}

// ─── Materials ────────────────────────────────────────────────────────────────

export async function getMaterials(
  page = 1,
  size = 20,
): Promise<PaginatedResponse<Material>> {
  const res = await fetch(`${BASE}/materials?page=${page}&size=${size}`)
  return handleResponse<PaginatedResponse<Material>>(res)
}

export async function getMaterial(id: string): Promise<Material> {
  const res = await fetch(`${BASE}/materials/${id}`)
  return handleResponse<Material>(res)
}

export async function createMaterial(data: Partial<Material>): Promise<Material> {
  const res = await fetch(`${BASE}/materials`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Material>(res)
}

export async function updateMaterial(id: string, data: Partial<Material>): Promise<Material> {
  const res = await fetch(`${BASE}/materials/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Material>(res)
}

export async function deleteMaterial(id: string): Promise<void> {
  const res = await fetch(`${BASE}/materials/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete material ${id}`)
}

// ─── Inventory ────────────────────────────────────────────────────────────────

export async function getInventory(
  page = 1,
  size = 20,
  materialId?: string,
  warehouse?: string,
): Promise<PaginatedResponse<Inventory>> {
  const params = new URLSearchParams({ page: String(page), size: String(size) })
  if (materialId) params.set('material_id', materialId)
  if (warehouse) params.set('warehouse', warehouse)
  const res = await fetch(`${BASE}/inventory?${params}`)
  return handleResponse<PaginatedResponse<Inventory>>(res)
}

export async function createInventory(data: Partial<Inventory>): Promise<Inventory> {
  const res = await fetch(`${BASE}/inventory`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Inventory>(res)
}

export async function updateInventory(id: string, data: Partial<Inventory>): Promise<Inventory> {
  const res = await fetch(`${BASE}/inventory/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Inventory>(res)
}

export async function deleteInventory(id: string): Promise<void> {
  const res = await fetch(`${BASE}/inventory/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete inventory record ${id}`)
}

// ─── Purchase Orders ──────────────────────────────────────────────────────────

export async function getPurchaseOrders(
  page = 1,
  size = 20,
  vendorId?: string,
  status?: string,
): Promise<PaginatedResponse<PurchaseOrder>> {
  const params = new URLSearchParams({ page: String(page), size: String(size) })
  if (vendorId) params.set('vendor_id', vendorId)
  if (status) params.set('status', status)
  const res = await fetch(`${BASE}/purchase-orders?${params}`)
  return handleResponse<PaginatedResponse<PurchaseOrder>>(res)
}

export async function createPurchaseOrder(data: Partial<PurchaseOrder>): Promise<PurchaseOrder> {
  const res = await fetch(`${BASE}/purchase-orders`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<PurchaseOrder>(res)
}

export async function updatePurchaseOrder(
  id: string,
  data: Partial<PurchaseOrder>,
): Promise<PurchaseOrder> {
  const res = await fetch(`${BASE}/purchase-orders/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<PurchaseOrder>(res)
}

export async function deletePurchaseOrder(id: string): Promise<void> {
  const res = await fetch(`${BASE}/purchase-orders/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete purchase order ${id}`)
}

// ─── Vendors ──────────────────────────────────────────────────────────────────

export async function getVendors(
  page = 1,
  size = 20,
  country?: string,
): Promise<PaginatedResponse<Vendor>> {
  const params = new URLSearchParams({ page: String(page), size: String(size) })
  if (country) params.set('country', country)
  const res = await fetch(`${BASE}/vendors?${params}`)
  return handleResponse<PaginatedResponse<Vendor>>(res)
}

export async function createVendor(data: Partial<Vendor>): Promise<Vendor> {
  const res = await fetch(`${BASE}/vendors`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Vendor>(res)
}

export async function updateVendor(id: string, data: Partial<Vendor>): Promise<Vendor> {
  const res = await fetch(`${BASE}/vendors/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Vendor>(res)
}

export async function deleteVendor(id: string): Promise<void> {
  const res = await fetch(`${BASE}/vendors/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete vendor ${id}`)
}

// ─── Cost Centers ─────────────────────────────────────────────────────────────

export async function getCostCenters(
  page = 1,
  size = 20,
  department?: string,
): Promise<PaginatedResponse<CostCenter>> {
  const params = new URLSearchParams({ page: String(page), size: String(size) })
  if (department) params.set('department', department)
  const res = await fetch(`${BASE}/cost-centers?${params}`)
  return handleResponse<PaginatedResponse<CostCenter>>(res)
}

export async function createCostCenter(data: Partial<CostCenter>): Promise<CostCenter> {
  const res = await fetch(`${BASE}/cost-centers`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<CostCenter>(res)
}

export async function updateCostCenter(id: string, data: Partial<CostCenter>): Promise<CostCenter> {
  const res = await fetch(`${BASE}/cost-centers/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<CostCenter>(res)
}

export async function deleteCostCenter(id: string): Promise<void> {
  const res = await fetch(`${BASE}/cost-centers/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete cost center ${id}`)
}
