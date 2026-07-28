import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT_CLS } from './FormField'
import type { Account } from '../../types'

interface AccountModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Account>) => void
  isPending: boolean
  initial?: Account | null
}

export function AccountModal({ isOpen, onClose, onSubmit, isPending, initial }: AccountModalProps) {
  const [form, setForm] = useState<Partial<Account>>({})

  useEffect(() => {
    setForm(initial ?? {})
  }, [initial, isOpen])

  const set = (key: keyof Account) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm(f => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      annual_revenue: form.annual_revenue ? Number(form.annual_revenue) : undefined,
      employee_count: form.employee_count ? Number(form.employee_count) : undefined,
    })
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? 'Edit Account' : 'New Account'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <FormField label="Name" required>
        <input className={INPUT_CLS} value={form.name ?? ''} onChange={set('name')} required />
      </FormField>
      <FormField label="Industry">
        <input className={INPUT_CLS} value={form.industry ?? ''} onChange={set('industry')} placeholder="Technology, Finance…" />
      </FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Billing City">
          <input className={INPUT_CLS} value={form.billing_city ?? ''} onChange={set('billing_city')} />
        </FormField>
        <FormField label="Country">
          <input className={INPUT_CLS} value={form.billing_country ?? ''} onChange={set('billing_country')} />
        </FormField>
      </div>
      <FormField label="Website">
        <input className={INPUT_CLS} value={form.website ?? ''} onChange={set('website')} placeholder="https://…" />
      </FormField>
      <FormField label="Phone">
        <input className={INPUT_CLS} value={form.phone ?? ''} onChange={set('phone')} />
      </FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Annual Revenue ($)">
          <input className={INPUT_CLS} type="number" value={form.annual_revenue ?? ''} onChange={set('annual_revenue')} />
        </FormField>
        <FormField label="Employee Count">
          <input className={INPUT_CLS} type="number" value={form.employee_count ?? ''} onChange={set('employee_count')} />
        </FormField>
      </div>
    </FormModal>
  )
}
