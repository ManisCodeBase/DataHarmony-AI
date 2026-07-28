import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT, SELECT } from './FormField'
import type { PayrollRecord } from '../../types'

interface PayrollModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<PayrollRecord>) => void
  isPending: boolean
  initial?: PayrollRecord | null
}

export function PayrollModal({ isOpen, onClose, onSubmit, isPending, initial }: PayrollModalProps) {
  const [form, setForm] = useState<Partial<PayrollRecord>>({ status: 'pending', tax_deduction: 0, benefits_deduction: 0 })

  useEffect(() => {
    setForm(initial ?? { status: 'pending', tax_deduction: 0, benefits_deduction: 0 })
  }, [initial, isOpen])

  const set = (key: keyof PayrollRecord) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm(f => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      gross_pay: form.gross_pay != null ? Number(form.gross_pay) : undefined,
      tax_deduction: form.tax_deduction != null ? Number(form.tax_deduction) : 0,
      benefits_deduction: form.benefits_deduction != null ? Number(form.benefits_deduction) : 0,
      net_pay: form.net_pay != null ? Number(form.net_pay) : undefined,
      payment_date: form.payment_date ? new Date(form.payment_date).toISOString() : undefined,
    })
  }

  return (
    <FormModal isOpen={isOpen} title={initial ? 'Edit Payroll Record' : 'New Payroll Record'} onClose={onClose} onSubmit={handleSubmit} isPending={isPending}>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Employee ID" required>
          <input className={INPUT} value={form.employee_id ?? ''} onChange={set('employee_id')} required />
        </FormField>
        <FormField label="Pay Period" required>
          <input className={INPUT} placeholder="2026-06" value={form.pay_period ?? ''} onChange={set('pay_period')} required />
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Gross Pay ($)" required>
          <input className={INPUT} type="number" value={form.gross_pay ?? ''} onChange={set('gross_pay')} required />
        </FormField>
        <FormField label="Net Pay ($)" required>
          <input className={INPUT} type="number" value={form.net_pay ?? ''} onChange={set('net_pay')} required />
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Tax Deduction ($)">
          <input className={INPUT} type="number" value={form.tax_deduction ?? 0} onChange={set('tax_deduction')} />
        </FormField>
        <FormField label="Benefits Deduction ($)">
          <input className={INPUT} type="number" value={form.benefits_deduction ?? 0} onChange={set('benefits_deduction')} />
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Payment Date">
          <input className={INPUT} type="date" value={form.payment_date?.slice(0, 10) ?? ''} onChange={set('payment_date')} />
        </FormField>
        <FormField label="Status">
          <select className={SELECT} value={form.status ?? 'pending'} onChange={set('status')}>
            <option value="pending">Pending</option>
            <option value="processed">Processed</option>
            <option value="paid">Paid</option>
          </select>
        </FormField>
      </div>
    </FormModal>
  )
}
