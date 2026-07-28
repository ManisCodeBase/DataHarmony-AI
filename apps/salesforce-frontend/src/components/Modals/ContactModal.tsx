import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT_CLS } from './FormField'
import type { Contact } from '../../types'

interface ContactModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Contact>) => void
  isPending: boolean
  initial?: Contact | null
}

export function ContactModal({ isOpen, onClose, onSubmit, isPending, initial }: ContactModalProps) {
  const [form, setForm] = useState<Partial<Contact>>({})

  useEffect(() => {
    setForm(initial ?? {})
  }, [initial, isOpen])

  const set = (key: keyof Contact) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm(f => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit(form)
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? 'Edit Contact' : 'New Contact'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <div className="grid grid-cols-2 gap-3">
        <FormField label="First Name" required>
          <input className={INPUT_CLS} value={form.first_name ?? ''} onChange={set('first_name')} required />
        </FormField>
        <FormField label="Last Name" required>
          <input className={INPUT_CLS} value={form.last_name ?? ''} onChange={set('last_name')} required />
        </FormField>
      </div>
      <FormField label="Account ID" required>
        <input className={INPUT_CLS} value={form.account_id ?? ''} onChange={set('account_id')} required placeholder="Enter account ID" />
      </FormField>
      <FormField label="Email">
        <input className={INPUT_CLS} type="email" value={form.email ?? ''} onChange={set('email')} />
      </FormField>
      <FormField label="Phone">
        <input className={INPUT_CLS} value={form.phone ?? ''} onChange={set('phone')} />
      </FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Title">
          <input className={INPUT_CLS} value={form.title ?? ''} onChange={set('title')} placeholder="VP, Manager…" />
        </FormField>
        <FormField label="Department">
          <input className={INPUT_CLS} value={form.department ?? ''} onChange={set('department')} placeholder="Sales, IT…" />
        </FormField>
      </div>
      <FormField label="Primary Contact">
        <div className="flex items-center gap-2 mt-1">
          <input
            type="checkbox"
            id="is_primary"
            checked={form.is_primary ?? false}
            onChange={e => setForm(f => ({ ...f, is_primary: e.target.checked }))}
            className="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-200"
          />
          <label htmlFor="is_primary" className="text-sm text-gray-700">Mark as primary contact</label>
        </div>
      </FormField>
    </FormModal>
  )
}
