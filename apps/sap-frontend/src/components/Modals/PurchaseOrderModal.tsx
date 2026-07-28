import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT, SELECT } from './FormField'
import type { PurchaseOrder } from '../../types'

interface PurchaseOrderModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<PurchaseOrder>) => void
  isPending: boolean
  initial?: PurchaseOrder | null
}

const PO_STATUSES = ['draft', 'approved', 'sent', 'received', 'cancelled'] as const

export function PurchaseOrderModal({ isOpen, onClose, onSubmit, isPending, initial }: PurchaseOrderModalProps) {
  const [form, setForm] = useState<Partial<PurchaseOrder>>({ status: 'draft', currency: 'USD' })

  useEffect(() => {
    setForm(initial ?? { status: 'draft', currency: 'USD' })
  }, [initial, isOpen])

  const set =
    (key: keyof PurchaseOrder) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      total_amount: form.total_amount != null ? Number(form.total_amount) : undefined,
    })
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? 'Edit Purchase Order' : 'New Purchase Order'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <div className="grid grid-cols-2 gap-3">
        <FormField label="PO Number" required>
          <input className={INPUT} value={form.po_number ?? ''} onChange={set('po_number')} required />
        </FormField>
        <FormField label="Vendor ID" required>
          <input className={INPUT} value={form.vendor_id ?? ''} onChange={set('vendor_id')} required />
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Cost Center ID">
          <input className={INPUT} value={form.cost_center_id ?? ''} onChange={set('cost_center_id')} />
        </FormField>
        <FormField label="Status">
          <select className={SELECT} value={form.status ?? 'draft'} onChange={set('status')}>
            {PO_STATUSES.map((s) => (
              <option key={s} value={s}>
                {s.charAt(0).toUpperCase() + s.slice(1)}
              </option>
            ))}
          </select>
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Total Amount">
          <input
            className={INPUT}
            type="number"
            step="0.01"
            value={form.total_amount ?? ''}
            onChange={set('total_amount')}
          />
        </FormField>
        <FormField label="Currency">
          <input className={INPUT} value={form.currency ?? 'USD'} onChange={set('currency')} />
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Order Date" required>
          <input
            className={INPUT}
            type="date"
            value={form.order_date ? form.order_date.slice(0, 10) : ''}
            onChange={(e) =>
              setForm((f) => ({ ...f, order_date: e.target.value ? new Date(e.target.value).toISOString() : '' }))
            }
            required
          />
        </FormField>
        <FormField label="Expected Delivery">
          <input
            className={INPUT}
            type="date"
            value={form.expected_delivery ? form.expected_delivery.slice(0, 10) : ''}
            onChange={(e) =>
              setForm((f) => ({
                ...f,
                expected_delivery: e.target.value ? new Date(e.target.value).toISOString() : undefined,
              }))
            }
          />
        </FormField>
      </div>
      <FormField label="Notes">
        <textarea
          className={INPUT + ' resize-none'}
          rows={3}
          value={form.notes ?? ''}
          onChange={set('notes')}
        />
      </FormField>
    </FormModal>
  )
}
