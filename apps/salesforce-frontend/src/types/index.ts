export interface Account {
  id: string
  name: string
  industry?: string
  website?: string
  phone?: string
  billing_city?: string
  billing_country?: string
  annual_revenue?: number
  employee_count?: number
  created_at: string
  updated_at: string
}

export interface Contact {
  id: string
  account_id: string
  first_name: string
  last_name: string
  email?: string
  phone?: string
  title?: string
  department?: string
  is_primary: boolean
  created_at: string
  updated_at: string
}

export interface PipelineStage {
  id: number
  name: string
  probability: number
  sort_order: number
}

export interface Opportunity {
  id: string
  account_id: string
  name: string
  stage_id: number
  amount?: number
  close_date?: string
  probability?: number
  description?: string
  owner?: string
  created_at: string
  updated_at: string
}

export interface Activity {
  id: string
  opportunity_id?: string
  contact_id?: string
  type: 'call' | 'email' | 'meeting' | 'note'
  subject: string
  description?: string
  activity_date: string
  duration_minutes?: number
  owner?: string
  created_at: string
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  pages: number
}
