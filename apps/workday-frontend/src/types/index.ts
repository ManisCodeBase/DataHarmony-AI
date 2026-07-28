export interface Department {
  id: string
  code: string
  name: string
  manager_name?: string
  location?: string
  headcount: number
  budget?: number
  created_at: string
  updated_at: string
}

export interface Employee {
  id: string
  employee_number: string
  first_name: string
  last_name: string
  email: string
  department_id?: string
  job_title?: string
  hire_date?: string
  employment_status: string
  salary?: number
  manager_id?: string
  location?: string
  phone?: string
  created_at: string
  updated_at: string
}

export interface LeaveRequest {
  id: string
  employee_id: string
  leave_type: string
  start_date: string
  end_date: string
  days_requested: number
  status: string
  reason?: string
  approved_by?: string
  created_at: string
  updated_at: string
}

export interface PayrollRecord {
  id: string
  employee_id: string
  pay_period: string
  gross_pay: number
  tax_deduction: number
  benefits_deduction: number
  net_pay: number
  payment_date?: string
  status: string
  created_at: string
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  pages: number
}
