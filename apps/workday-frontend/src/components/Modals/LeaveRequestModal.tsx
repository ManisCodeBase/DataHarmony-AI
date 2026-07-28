import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT, SELECT } from './FormField'
import type { LeaveRequest } from '../../types'

interface LeaveRequestModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<LeaveRequest>) => void
  isPending: boolean
  initial?: LeaveRequest | null
}

export function LeaveRequestModal({ isOpen, onClose, onSubmit, isPending, initial }: LeaveRequestModalProps) {
  const [form, setForm] = useState<Partial<LeaveRequest>>({ status: 'pending', leave_type: 'annual' })

  useEffect(() => {
    setForm(initial ?? { status: 'pending', leave_type: 'annual' })
  }, [initial, isOpen])

  const set = (key: keyof LeaveRequest) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
    setForm(f => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      days_requested: form.days_requested != null ? Number(form.days_requested) : undefined,
      start_date: form.start_date ? new Date(form.start_date).toISOString() : undefined,
      end_date: form.end_date ? new Date(form.end_date).toISOString() : undefined,
    })
  }

  return (
    <FormModal isOpen={isOpen} title={initial ? 'Edit Leave Request' : 'New Leave Request'} onClose={onClose} onSubmit={handleSubmit} isPending={isPending}>
      <FormField label="Employee ID" required>
        <input className={INPUT} value={form.employee_id ?? ''} onChange={set('employee_id')} required />
      </FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Leave Type" required>
          <select className={SELECT} value={form.leave_type ?? 'annual'} onChange={set('leave_type')}>
            <option value="annual">Annual</option>
            <option value="sick">Sick</option>
            <option value="personal">Personal</option>
            <option value="maternity">Maternity</option>
            <option value="paternity">Paternity</option>
          </select>
        </FormField>
        <FormField label="Status">
          <select className={SELECT} value={form.status ?? 'pending'} onChange={set('status')}>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Start Date" required>
          <input className={INPUT} type="date" value={form.start_date?.slice(0, 10) ?? ''} onChange={set('start_date')} required />
        </FormField>
        <FormField label="End Date" required>
          <input className={INPUT} type="date" value={form.end_date?.slice(0, 10) ?? ''} onChange={set('end_date')} required />
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Days Requested" required>
          <input className={INPUT} type="number" value={form.days_requested ?? ''} onChange={set('days_requested')} required />
        </FormField>
        <FormField label="Approved By">
          <input className={INPUT} value={form.approved_by ?? ''} onChange={set('approved_by')} />
        </FormField>
      </div>
      <FormField label="Reason">
        <textarea className={INPUT + ' resize-none'} rows={3} value={form.reason ?? ''} onChange={set('reason')} />
      </FormField>
    </FormModal>
  )
}
