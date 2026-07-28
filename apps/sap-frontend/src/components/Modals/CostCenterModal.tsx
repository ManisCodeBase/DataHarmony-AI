import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT } from './FormField'
import type { CostCenter } from '../../types'

interface CostCenterModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<CostCenter>) => void
  isPending: boolean
  initial?: CostCenter | null
}

export function CostCenterModal({ isOpen, onClose, onSubmit, isPending, initial }: CostCenterModalProps) {
  const [form, setForm] = useState<Partial<CostCenter>>({ is_active: true, spent: 0 })

  useEffect(() => {
    setForm(initial ?? { is_active: true, spent: 0 })
  }, [initial, isOpen])

  const set =
    (key: keyof CostCenter) =>
    (e: React.ChangeEvent<HTMLInputElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      budget: form.budget != null ? Number(form.budget) : undefined,
      spent: form.spent != null ? Number(form.spent) : 0,
    })
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? 'Edit Cost Center' : 'New Cost Center'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Code" required>
          <input className={INPUT} value={form.code ?? ''} onChange={set('code')} required />
        </FormField>
        <FormField label="Name" required>
          <input className={INPUT} value={form.name ?? ''} onChange={set('name')} required />
        </FormField>
      </div>
      <FormField label="Department">
        <input className={INPUT} value={form.department ?? ''} onChange={set('department')} />
      </FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Budget ($)">
          <input
            className={INPUT}
            type="number"
            step="0.01"
            value={form.budget ?? ''}
            onChange={set('budget')}
          />
        </FormField>
        <FormField label="Spent ($)">
          <input
            className={INPUT}
            type="number"
            step="0.01"
            value={form.spent ?? 0}
            onChange={set('spent')}
          />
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
