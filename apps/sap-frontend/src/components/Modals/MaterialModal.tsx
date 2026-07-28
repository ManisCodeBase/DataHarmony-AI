import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT } from './FormField'
import type { Material } from '../../types'

interface MaterialModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Material>) => void
  isPending: boolean
  initial?: Material | null
}

export function MaterialModal({ isOpen, onClose, onSubmit, isPending, initial }: MaterialModalProps) {
  const [form, setForm] = useState<Partial<Material>>({ unit_of_measure: 'EA', is_active: true })

  useEffect(() => {
    setForm(initial ?? { unit_of_measure: 'EA', is_active: true })
  }, [initial, isOpen])

  const set =
    (key: keyof Material) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      standard_price: form.standard_price != null ? Number(form.standard_price) : undefined,
      weight_kg: form.weight_kg != null ? Number(form.weight_kg) : undefined,
    })
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? 'Edit Material' : 'New Material'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <FormField label="Material Number" required>
        <input className={INPUT} value={form.material_number ?? ''} onChange={set('material_number')} required />
      </FormField>
      <FormField label="Description" required>
        <input className={INPUT} value={form.description ?? ''} onChange={set('description')} required />
      </FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Category">
          <input className={INPUT} value={form.category ?? ''} onChange={set('category')} />
        </FormField>
        <FormField label="Unit of Measure">
          <input className={INPUT} value={form.unit_of_measure ?? 'EA'} onChange={set('unit_of_measure')} />
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Standard Price ($)">
          <input
            className={INPUT}
            type="number"
            step="0.01"
            value={form.standard_price ?? ''}
            onChange={set('standard_price')}
          />
        </FormField>
        <FormField label="Weight (kg)">
          <input
            className={INPUT}
            type="number"
            step="0.01"
            value={form.weight_kg ?? ''}
            onChange={set('weight_kg')}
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
