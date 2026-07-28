import { useState } from 'react'
import { Users, Building, Calendar, DollarSign, Plus } from 'lucide-react'
import type { ColumnDef } from '@tanstack/react-table'
import { format } from 'date-fns'
import { useMutation, useQueryClient } from '@tanstack/react-query'

import { usePollingData } from '../hooks/usePolling'
import { StatCard } from '../components/StatCard'
import { LiveIndicator } from '../components/LiveIndicator'
import { LiveGrid } from '../components/DataGrid/LiveGrid'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { EmployeeModal } from '../components/Modals/EmployeeModal'
import { DepartmentModal } from '../components/Modals/DepartmentModal'
import { LeaveRequestModal } from '../components/Modals/LeaveRequestModal'
import { PayrollModal } from '../components/Modals/PayrollModal'
import {
  getEmployees,
  createEmployee,
  updateEmployee,
  deleteEmployee,
  getDepartments,
  createDepartment,
  updateDepartment,
  deleteDepartment,
  getLeaveRequests,
  createLeaveRequest,
  updateLeaveRequest,
  deleteLeaveRequest,
  getPayrollRecords,
  createPayrollRecord,
  updatePayrollRecord,
  deletePayrollRecord,
} from '../api/workdayApi'
import type { Employee, Department, LeaveRequest, PayrollRecord } from '../types'

type Tab = 'employees' | 'departments' | 'leave_requests' | 'payroll'

const BRAND = '#FA4616'

// ─── Status badge helper ──────────────────────────────────────────────────────

function StatusBadge({ status }: Readonly<{ status: string }>) {
  const map: Record<string, string> = {
    active: 'bg-green-100 text-green-800',
    approved: 'bg-green-100 text-green-800',
    paid: 'bg-green-100 text-green-800',
    processed: 'bg-blue-100 text-blue-800',
    pending: 'bg-yellow-100 text-yellow-800',
    on_leave: 'bg-orange-100 text-orange-800',
    inactive: 'bg-gray-100 text-gray-600',
    rejected: 'bg-red-100 text-red-800',
    cancelled: 'bg-gray-100 text-gray-600',
  }
  const cls = map[status] ?? 'bg-gray-100 text-gray-600'
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${cls}`}>
      {status.replace('_', ' ')}
    </span>
  )
}

function formatUSD(amount?: number) {
  if (amount == null) return '—'
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(amount)
}

function formatDate(dateStr?: string) {
  if (!dateStr) return '—'
  try {
    return format(new Date(dateStr), 'MMM d, yyyy')
  } catch {
    return dateStr
  }
}

// ─── Column definitions ───────────────────────────────────────────────────────

const employeeColumns: ColumnDef<Employee, unknown>[] = [
  { accessorKey: 'employee_number', header: 'Emp #' },
  {
    id: 'full_name',
    header: 'Name',
    cell: ({ row }) => `${row.original.first_name} ${row.original.last_name}`,
  },
  { accessorKey: 'job_title', header: 'Job Title', cell: ({ getValue }) => (getValue() as string) ?? '—' },
  { accessorKey: 'department_id', header: 'Dept', cell: ({ getValue }) => (getValue() as string) ?? '—' },
  {
    accessorKey: 'employment_status',
    header: 'Status',
    cell: ({ getValue }) => <StatusBadge status={getValue() as string} />,
  },
  {
    accessorKey: 'salary',
    header: 'Salary',
    cell: ({ getValue }) => formatUSD(getValue() as number | undefined),
  },
]

const departmentColumns: ColumnDef<Department, unknown>[] = [
  { accessorKey: 'code', header: 'Code' },
  { accessorKey: 'name', header: 'Name' },
  { accessorKey: 'manager_name', header: 'Manager', cell: ({ getValue }) => (getValue() as string) ?? '—' },
  { accessorKey: 'location', header: 'Location', cell: ({ getValue }) => (getValue() as string) ?? '—' },
  { accessorKey: 'headcount', header: 'Headcount' },
  {
    accessorKey: 'budget',
    header: 'Budget',
    cell: ({ getValue }) => formatUSD(getValue() as number | undefined),
  },
]

const leaveColumns: ColumnDef<LeaveRequest, unknown>[] = [
  { accessorKey: 'employee_id', header: 'Employee' },
  { accessorKey: 'leave_type', header: 'Type' },
  {
    accessorKey: 'start_date',
    header: 'Start',
    cell: ({ getValue }) => formatDate(getValue() as string),
  },
  {
    accessorKey: 'end_date',
    header: 'End',
    cell: ({ getValue }) => formatDate(getValue() as string),
  },
  { accessorKey: 'days_requested', header: 'Days' },
  {
    accessorKey: 'status',
    header: 'Status',
    cell: ({ getValue }) => <StatusBadge status={getValue() as string} />,
  },
]

const payrollColumns: ColumnDef<PayrollRecord, unknown>[] = [
  { accessorKey: 'employee_id', header: 'Employee' },
  { accessorKey: 'pay_period', header: 'Pay Period' },
  {
    accessorKey: 'gross_pay',
    header: 'Gross Pay',
    cell: ({ getValue }) => formatUSD(getValue() as number),
  },
  {
    accessorKey: 'net_pay',
    header: 'Net Pay',
    cell: ({ getValue }) => formatUSD(getValue() as number),
  },
  {
    accessorKey: 'status',
    header: 'Status',
    cell: ({ getValue }) => <StatusBadge status={getValue() as string} />,
  },
]

// ─── Toolbar ─────────────────────────────────────────────────────────────────

function Toolbar({ label, onClick }: Readonly<{ label: string; onClick: () => void }>) {
  return (
    <div className="flex justify-end mb-3">
      <button
        onClick={onClick}
        className="inline-flex items-center gap-1.5 px-3 py-2 text-sm font-medium text-white rounded-lg shadow-sm hover:opacity-90"
        style={{ backgroundColor: BRAND }}
      >
        <Plus size={15} />
        {label}
      </button>
    </div>
  )
}

// ─── Dashboard ────────────────────────────────────────────────────────────────

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<Tab>('employees')
  const queryClient = useQueryClient()

  // ── Modal state ──────────────────────────────────────────────────────────────
  const [employeeModal, setEmployeeModal] = useState<{ open: boolean; record: Employee | null }>({ open: false, record: null })
  const [deptModal, setDeptModal] = useState<{ open: boolean; record: Department | null }>({ open: false, record: null })
  const [leaveModal, setLeaveModal] = useState<{ open: boolean; record: LeaveRequest | null }>({ open: false, record: null })
  const [payrollModal, setPayrollModal] = useState<{ open: boolean; record: PayrollRecord | null }>({ open: false, record: null })
  const [deleteTarget, setDeleteTarget] = useState<{ type: string; id: string; name: string } | null>(null)

  // ── Queries ───────────────────────────────────────────────────────────────────
  const employeesQuery = usePollingData(['employees'], () => getEmployees(1, 100))
  const departmentsQuery = usePollingData(['departments'], () => getDepartments(1, 100))
  const leaveQuery = usePollingData(['leave-requests'], () => getLeaveRequests(1, 100))
  const payrollQuery = usePollingData(['payroll-records'], () => getPayrollRecords(1, 100))

  const employees = employeesQuery.data?.items ?? []
  const departments = departmentsQuery.data?.items ?? []
  const leaveRequests = leaveQuery.data?.items ?? []
  const payrollRecords = payrollQuery.data?.items ?? []

  const pendingLeave = leaveRequests.filter((lr) => lr.status === 'pending').length
  const isLive = !employeesQuery.isLoading

  // ── Employee mutations ────────────────────────────────────────────────────────
  const createEmployeeMut = useMutation({
    mutationFn: createEmployee,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['employees'] }); setEmployeeModal({ open: false, record: null }) },
  })
  const updateEmployeeMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Employee> }) => updateEmployee(id, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['employees'] }); setEmployeeModal({ open: false, record: null }) },
  })
  const deleteEmployeeMut = useMutation({
    mutationFn: deleteEmployee,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['employees'] }); setDeleteTarget(null) },
  })

  // ── Department mutations ──────────────────────────────────────────────────────
  const createDeptMut = useMutation({
    mutationFn: createDepartment,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['departments'] }); setDeptModal({ open: false, record: null }) },
  })
  const updateDeptMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Department> }) => updateDepartment(id, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['departments'] }); setDeptModal({ open: false, record: null }) },
  })
  const deleteDeptMut = useMutation({
    mutationFn: deleteDepartment,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['departments'] }); setDeleteTarget(null) },
  })

  // ── Leave request mutations ───────────────────────────────────────────────────
  const createLeaveMut = useMutation({
    mutationFn: createLeaveRequest,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['leave-requests'] }); setLeaveModal({ open: false, record: null }) },
  })
  const updateLeaveMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<LeaveRequest> }) => updateLeaveRequest(id, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['leave-requests'] }); setLeaveModal({ open: false, record: null }) },
  })
  const deleteLeaveMut = useMutation({
    mutationFn: deleteLeaveRequest,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['leave-requests'] }); setDeleteTarget(null) },
  })

  // ── Payroll mutations ─────────────────────────────────────────────────────────
  const createPayrollMut = useMutation({
    mutationFn: createPayrollRecord,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['payroll-records'] }); setPayrollModal({ open: false, record: null }) },
  })
  const updatePayrollMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<PayrollRecord> }) => updatePayrollRecord(id, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['payroll-records'] }); setPayrollModal({ open: false, record: null }) },
  })
  const deletePayrollMut = useMutation({
    mutationFn: deletePayrollRecord,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['payroll-records'] }); setDeleteTarget(null) },
  })

  // ── Handlers ──────────────────────────────────────────────────────────────────
  function handleEmployeeSubmit(data: Partial<Employee>) {
    if (employeeModal.record) {
      updateEmployeeMut.mutate({ id: employeeModal.record.id, data })
    } else {
      createEmployeeMut.mutate(data)
    }
  }

  function handleDeptSubmit(data: Partial<Department>) {
    if (deptModal.record) {
      updateDeptMut.mutate({ id: deptModal.record.id, data })
    } else {
      createDeptMut.mutate(data)
    }
  }

  function handleLeaveSubmit(data: Partial<LeaveRequest>) {
    if (leaveModal.record) {
      updateLeaveMut.mutate({ id: leaveModal.record.id, data })
    } else {
      createLeaveMut.mutate(data)
    }
  }

  function handlePayrollSubmit(data: Partial<PayrollRecord>) {
    if (payrollModal.record) {
      updatePayrollMut.mutate({ id: payrollModal.record.id, data })
    } else {
      createPayrollMut.mutate(data)
    }
  }

  function handleDeleteConfirm() {
    if (!deleteTarget) return
    if (deleteTarget.type === 'employee') deleteEmployeeMut.mutate(deleteTarget.id)
    else if (deleteTarget.type === 'department') deleteDeptMut.mutate(deleteTarget.id)
    else if (deleteTarget.type === 'leave') deleteLeaveMut.mutate(deleteTarget.id)
    else if (deleteTarget.type === 'payroll') deletePayrollMut.mutate(deleteTarget.id)
  }

  const isDeletePending =
    deleteEmployeeMut.isPending || deleteDeptMut.isPending || deleteLeaveMut.isPending || deletePayrollMut.isPending

  const tabs: { id: Tab; label: string }[] = [
    { id: 'employees', label: 'Employees' },
    { id: 'departments', label: 'Departments' },
    { id: 'leave_requests', label: 'Leave Requests' },
    { id: 'payroll', label: 'Payroll' },
  ]

  // ── Toolbar per tab ───────────────────────────────────────────────────────────

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div
              className="w-8 h-8 rounded flex items-center justify-center text-white font-bold text-sm"
              style={{ backgroundColor: BRAND }}
            >
              W
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900">Workday HCM Simulation</h1>
              <p className="text-xs text-gray-500">Human Capital Management · MCP Demo</p>
            </div>
          </div>
          <LiveIndicator isLive={isLive} lastUpdated={isLive ? new Date() : undefined} />
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-6 space-y-6">
        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard
            title="Total Employees"
            value={employeesQuery.data?.total ?? '—'}
            icon={<Users size={20} />}
            color="bg-[#FA4616]"
          />
          <StatCard
            title="Departments"
            value={departmentsQuery.data?.total ?? '—'}
            icon={<Building size={20} />}
            color="bg-[#C73710]"
          />
          <StatCard
            title="Pending Leave"
            value={pendingLeave}
            icon={<Calendar size={20} />}
            color="bg-amber-500"
          />
          <StatCard
            title="Payroll Records"
            value={payrollQuery.data?.total ?? '—'}
            icon={<DollarSign size={20} />}
            color="bg-emerald-600"
          />
        </div>

        {/* Tabs */}
        <div className="border-b border-gray-200">
          <nav className="flex gap-1">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-4 py-2.5 text-sm font-medium rounded-t-lg transition-colors ${
                  activeTab === tab.id
                    ? 'text-white'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                }`}
                style={activeTab === tab.id ? { backgroundColor: BRAND } : {}}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        </div>

        {/* Grids */}
        {activeTab === 'employees' && (
          <>
            <Toolbar label="New Employee" onClick={() => setEmployeeModal({ open: true, record: null })} />
            <LiveGrid<Employee>
              data={employees}
              columns={employeeColumns}
              isLoading={employeesQuery.isLoading}
              onEdit={(row) => setEmployeeModal({ open: true, record: row })}
              onDelete={(row) => setDeleteTarget({ type: 'employee', id: row.id, name: `${row.first_name} ${row.last_name}` })}
            />
          </>
        )}
        {activeTab === 'departments' && (
          <>
            <Toolbar label="New Department" onClick={() => setDeptModal({ open: true, record: null })} />
            <LiveGrid<Department>
              data={departments}
              columns={departmentColumns}
              isLoading={departmentsQuery.isLoading}
              onEdit={(row) => setDeptModal({ open: true, record: row })}
              onDelete={(row) => setDeleteTarget({ type: 'department', id: row.id, name: row.name })}
            />
          </>
        )}
        {activeTab === 'leave_requests' && (
          <>
            <Toolbar label="New Leave Request" onClick={() => setLeaveModal({ open: true, record: null })} />
            <LiveGrid<LeaveRequest>
              data={leaveRequests}
              columns={leaveColumns}
              isLoading={leaveQuery.isLoading}
              onEdit={(row) => setLeaveModal({ open: true, record: row })}
              onDelete={(row) => setDeleteTarget({ type: 'leave', id: row.id, name: `Leave #${row.id.slice(0, 8)}` })}
            />
          </>
        )}
        {activeTab === 'payroll' && (
          <>
            <Toolbar label="New Payroll Record" onClick={() => setPayrollModal({ open: true, record: null })} />
            <LiveGrid<PayrollRecord>
              data={payrollRecords}
              columns={payrollColumns}
              isLoading={payrollQuery.isLoading}
              onEdit={(row) => setPayrollModal({ open: true, record: row })}
              onDelete={(row) => setDeleteTarget({ type: 'payroll', id: row.id, name: `Payroll ${row.pay_period}` })}
            />
          </>
        )}
      </main>

      {/* Modals */}
      <EmployeeModal
        isOpen={employeeModal.open}
        onClose={() => setEmployeeModal({ open: false, record: null })}
        onSubmit={handleEmployeeSubmit}
        isPending={createEmployeeMut.isPending || updateEmployeeMut.isPending}
        initial={employeeModal.record}
      />
      <DepartmentModal
        isOpen={deptModal.open}
        onClose={() => setDeptModal({ open: false, record: null })}
        onSubmit={handleDeptSubmit}
        isPending={createDeptMut.isPending || updateDeptMut.isPending}
        initial={deptModal.record}
      />
      <LeaveRequestModal
        isOpen={leaveModal.open}
        onClose={() => setLeaveModal({ open: false, record: null })}
        onSubmit={handleLeaveSubmit}
        isPending={createLeaveMut.isPending || updateLeaveMut.isPending}
        initial={leaveModal.record}
      />
      <PayrollModal
        isOpen={payrollModal.open}
        onClose={() => setPayrollModal({ open: false, record: null })}
        onSubmit={handlePayrollSubmit}
        isPending={createPayrollMut.isPending || updatePayrollMut.isPending}
        initial={payrollModal.record}
      />
      <ConfirmDialog
        isOpen={!!deleteTarget}
        title="Delete Record"
        message={`Are you sure you want to delete "${deleteTarget?.name}"? This action cannot be undone.`}
        onConfirm={handleDeleteConfirm}
        onCancel={() => setDeleteTarget(null)}
        isPending={isDeletePending}
      />
    </div>
  )
}
