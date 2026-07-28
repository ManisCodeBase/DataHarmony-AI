import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT, SELECT } from './FormField'
import type { Employee } from '../../types'

interface EmployeeModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Employee>) => void
  isPending: boolean
  initial?: Employee | null
}

export function EmployeeModal({ isOpen, onClose, onSubmit, isPending, initial }: EmployeeModalProps) {
  const [form, setForm] = useState<Partial<Employee>>({ employment_status: 'active' })

  useEffect(() => {
    setForm(initial ?? { employment_status: 'active' })
  }, [initial, isOpen])

  const set = (key: keyof Employee) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm(f => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      salary: form.salary != null && form.salary !== ('' as unknown as number) ? Number(form.salary) : undefined,
      hire_date: form.hire_date ? new Date(form.hire_date).toISOString() : undefined,
    })
  }

  return (
    <FormModal isOpen={isOpen} title={initial ? 'Edit Employee' : 'New Employee'} onClose={onClose} onSubmit={handleSubmit} isPending={isPending}>
      <FormField label="Employee Number" required><input className={INPUT} value={form.employee_number ?? ''} onChange={set('employee_number')} required /></FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="First Name" required><input className={INPUT} value={form.first_name ?? ''} onChange={set('first_name')} required /></FormField>
        <FormField label="Last Name" required><input className={INPUT} value={form.last_name ?? ''} onChange={set('last_name')} required /></FormField>
      </div>
      <FormField label="Email" required><input className={INPUT} type="email" value={form.email ?? ''} onChange={set('email')} required /></FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Department ID"><input className={INPUT} value={form.department_id ?? ''} onChange={set('department_id')} /></FormField>
        <FormField label="Job Title"><input className={INPUT} value={form.job_title ?? ''} onChange={set('job_title')} /></FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Hire Date"><input className={INPUT} type="date" value={form.hire_date ? String(form.hire_date).slice(0, 10) : ''} onChange={set('hire_date')} /></FormField>
        <FormField label="Status">
          <select className={SELECT} value={form.employment_status ?? 'active'} onChange={set('employment_status')}>
            <option value="active">Active</option>
            <option value="on_leave">On Leave</option>
            <option value="inactive">Inactive</option>
          </select>
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Salary ($)"><input className={INPUT} type="number" value={form.salary ?? ''} onChange={set('salary')} /></FormField>
        <FormField label="Location"><input className={INPUT} value={form.location ?? ''} onChange={set('location')} /></FormField>
      </div>
      <FormField label="Phone"><input className={INPUT} value={form.phone ?? ''} onChange={set('phone')} /></FormField>
    </FormModal>
  )
}
