import type {
  Department,
  Employee,
  LeaveRequest,
  PayrollRecord,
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

// ─── Employees ────────────────────────────────────────────────────────────────

export async function getEmployees(
  page = 1,
  size = 20,
  departmentId?: string,
  employmentStatus?: string,
): Promise<PaginatedResponse<Employee>> {
  const params = new URLSearchParams({ page: String(page), size: String(size) })
  if (departmentId) params.set('department_id', departmentId)
  if (employmentStatus) params.set('employment_status', employmentStatus)
  const res = await fetch(`${BASE}/employees?${params}`)
  return handleResponse<PaginatedResponse<Employee>>(res)
}

export async function getEmployee(id: string): Promise<Employee> {
  const res = await fetch(`${BASE}/employees/${id}`)
  return handleResponse<Employee>(res)
}

export async function createEmployee(data: Partial<Employee>): Promise<Employee> {
  const res = await fetch(`${BASE}/employees`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Employee>(res)
}

export async function updateEmployee(id: string, data: Partial<Employee>): Promise<Employee> {
  const res = await fetch(`${BASE}/employees/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Employee>(res)
}

export async function deleteEmployee(id: string): Promise<void> {
  const res = await fetch(`${BASE}/employees/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete employee ${id}`)
}

// ─── Departments ──────────────────────────────────────────────────────────────

export async function getDepartments(
  page = 1,
  size = 20,
): Promise<PaginatedResponse<Department>> {
  const res = await fetch(`${BASE}/departments?page=${page}&size=${size}`)
  return handleResponse<PaginatedResponse<Department>>(res)
}

export async function getDepartment(id: string): Promise<Department> {
  const res = await fetch(`${BASE}/departments/${id}`)
  return handleResponse<Department>(res)
}

export async function createDepartment(data: Partial<Department>): Promise<Department> {
  const res = await fetch(`${BASE}/departments`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Department>(res)
}

export async function updateDepartment(id: string, data: Partial<Department>): Promise<Department> {
  const res = await fetch(`${BASE}/departments/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Department>(res)
}

export async function deleteDepartment(id: string): Promise<void> {
  const res = await fetch(`${BASE}/departments/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete department ${id}`)
}

// ─── Leave Requests ───────────────────────────────────────────────────────────

export async function getLeaveRequests(
  page = 1,
  size = 20,
  employeeId?: string,
  status?: string,
  leaveType?: string,
): Promise<PaginatedResponse<LeaveRequest>> {
  const params = new URLSearchParams({ page: String(page), size: String(size) })
  if (employeeId) params.set('employee_id', employeeId)
  if (status) params.set('status', status)
  if (leaveType) params.set('leave_type', leaveType)
  const res = await fetch(`${BASE}/leave-requests?${params}`)
  return handleResponse<PaginatedResponse<LeaveRequest>>(res)
}

export async function createLeaveRequest(data: Partial<LeaveRequest>): Promise<LeaveRequest> {
  const res = await fetch(`${BASE}/leave-requests`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<LeaveRequest>(res)
}

export async function updateLeaveRequest(id: string, data: Partial<LeaveRequest>): Promise<LeaveRequest> {
  const res = await fetch(`${BASE}/leave-requests/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<LeaveRequest>(res)
}

export async function deleteLeaveRequest(id: string): Promise<void> {
  const res = await fetch(`${BASE}/leave-requests/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete leave request ${id}`)
}

// ─── Payroll Records ──────────────────────────────────────────────────────────

export async function getPayrollRecords(
  page = 1,
  size = 20,
  employeeId?: string,
  payPeriod?: string,
): Promise<PaginatedResponse<PayrollRecord>> {
  const params = new URLSearchParams({ page: String(page), size: String(size) })
  if (employeeId) params.set('employee_id', employeeId)
  if (payPeriod) params.set('pay_period', payPeriod)
  const res = await fetch(`${BASE}/payroll-records?${params}`)
  return handleResponse<PaginatedResponse<PayrollRecord>>(res)
}

export async function createPayrollRecord(data: Partial<PayrollRecord>): Promise<PayrollRecord> {
  const res = await fetch(`${BASE}/payroll-records`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<PayrollRecord>(res)
}

export async function updatePayrollRecord(id: string, data: Partial<PayrollRecord>): Promise<PayrollRecord> {
  const res = await fetch(`${BASE}/payroll-records/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<PayrollRecord>(res)
}

export async function deletePayrollRecord(id: string): Promise<void> {
  const res = await fetch(`${BASE}/payroll-records/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete payroll record ${id}`)
}

