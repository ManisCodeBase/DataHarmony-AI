import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT } from './FormField'
import type { Vendor } from '../../types'

interface VendorModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Vendor>) => void
  isPending: boolean
  initial?: Vendor | null
}

export function VendorModal({ isOpen, onClose, onSubmit, isPending, initial }: VendorModalProps) {
  const [form, setForm] = useState<Partial<Vendor>>({ is_active: true })

  useEffect(() => {
    setForm(initial ?? { is_active: true })
  }, [initial, isOpen])

  const set =
    (key: keyof Vendor) =>
    (e: React.ChangeEvent<HTMLInputElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit(form)
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? 'Edit Vendor' : 'New Vendor'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Name" required>
          <input className={INPUT} value={form.name ?? ''} onChange={set('name')} required />
        </FormField>
        <FormField label="Code" required>
          <input className={INPUT} value={form.code ?? ''} onChange={set('code')} required />
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Contact Name">
          <input className={INPUT} value={form.contact_name ?? ''} onChange={set('contact_name')} />
        </FormField>
        <FormField label="Email">
          <input className={INPUT} type="email" value={form.email ?? ''} onChange={set('email')} />
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Phone">
          <input className={INPUT} value={form.phone ?? ''} onChange={set('phone')} />
        </FormField>
        <FormField label="Payment Terms">
          <input className={INPUT} value={form.payment_terms ?? ''} onChange={set('payment_terms')} />
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Country">
          <input className={INPUT} value={form.country ?? ''} onChange={set('country')} />
        </FormField>
        <FormField label="City">
          <input className={INPUT} value={form.city ?? ''} onChange={set('city')} />
        </FormField>
      </div>
      <FormField label="Active">
        <label className="flex items-center gap-2 text-sm text-gray-700">
          <input
            type="checkbox"
            checked={form.is_active ?? true}
            onChange={(e) => setForm((f) => ({ ...f, is_active: e.target.checked }))}
            className="rounded"
          />
          Active
        </label>
      </FormField>
    </FormModal>
  )
}
