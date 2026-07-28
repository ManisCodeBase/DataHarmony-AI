import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT } from './FormField'
import type { Inventory } from '../../types'

interface InventoryModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Inventory>) => void
  isPending: boolean
  initial?: Inventory | null
}

export function InventoryModal({ isOpen, onClose, onSubmit, isPending, initial }: InventoryModalProps) {
  const [form, setForm] = useState<Partial<Inventory>>({ quantity_on_hand: 0, quantity_reserved: 0 })

  useEffect(() => {
    setForm(initial ?? { quantity_on_hand: 0, quantity_reserved: 0 })
  }, [initial, isOpen])

  const set =
    (key: keyof Inventory) =>
    (e: React.ChangeEvent<HTMLInputElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      quantity_on_hand: form.quantity_on_hand != null ? Number(form.quantity_on_hand) : 0,
      quantity_reserved: form.quantity_reserved != null ? Number(form.quantity_reserved) : 0,
      reorder_point: form.reorder_point != null ? Number(form.reorder_point) : undefined,
    })
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? 'Edit Inventory Record' : 'New Inventory Record'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <FormField label="Material ID" required>
        <input className={INPUT} value={form.material_id ?? ''} onChange={set('material_id')} required />
      </FormField>
      <FormField label="Warehouse" required>
        <input className={INPUT} value={form.warehouse ?? ''} onChange={set('warehouse')} required />
      </FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Qty on Hand">
          <input
            className={INPUT}
            type="number"
            step="1"
            value={form.quantity_on_hand ?? 0}
            onChange={set('quantity_on_hand')}
          />
        </FormField>
        <FormField label="Qty Reserved">
          <input
            className={INPUT}
            type="number"
            step="1"
            value={form.quantity_reserved ?? 0}
            onChange={set('quantity_reserved')}
          />
        </FormField>
      </div>
      <FormField label="Reorder Point">
        <input
          className={INPUT}
          type="number"
          step="1"
          value={form.reorder_point ?? ''}
          onChange={set('reorder_point')}
        />
      </FormField>
    </FormModal>
  )
}
