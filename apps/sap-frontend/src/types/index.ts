export interface Material {
  id: string
  material_number: string
  description: string
  category?: string
  unit_of_measure: string
  standard_price?: number
  weight_kg?: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface Inventory {
  id: string
  material_id: string
  warehouse: string
  quantity_on_hand: number
  quantity_reserved: number
  reorder_point?: number
  last_movement_date?: string
  updated_at: string
}

export interface Vendor {
  id: string
  name: string
  code: string
  contact_name?: string
  email?: string
  phone?: string
  country?: string
  city?: string
  is_active: boolean
  payment_terms?: string
  created_at: string
  updated_at: string
}

export interface PurchaseOrder {
  id: string
  po_number: string
  vendor_id: string
  cost_center_id?: string
  status: string
  total_amount?: number
  currency: string
  order_date: string
  expected_delivery?: string
  notes?: string
  created_at: string
  updated_at: string
}

export interface CostCenter {
  id: string
  code: string
  name: string
  department?: string
  budget?: number
  spent: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  pages: number
}
