import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT_CLS } from './FormField'
import type { Opportunity } from '../../types'

interface OpportunityModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Opportunity>) => void
  isPending: boolean
  initial?: Opportunity | null
}

export function OpportunityModal({ isOpen, onClose, onSubmit, isPending, initial }: OpportunityModalProps) {
  const [form, setForm] = useState<Partial<Opportunity>>({})

  useEffect(() => {
    setForm(initial ?? {})
  }, [initial, isOpen])

  const set = (key: keyof Opportunity) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
    setForm(f => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      stage_id: form.stage_id ? Number(form.stage_id) : undefined,
      amount: form.amount ? Number(form.amount) : undefined,
      probability: form.probability != null ? Number(form.probability) : undefined,
    })
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? 'Edit Opportunity' : 'New Opportunity'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <FormField label="Name" required>
        <input className={INPUT_CLS} value={form.name ?? ''} onChange={set('name')} required />
      </FormField>
      <FormField label="Account ID" required>
        <input className={INPUT_CLS} value={form.account_id ?? ''} onChange={set('account_id')} required placeholder="Enter account ID" />
      </FormField>
      <FormField label="Stage ID" required>
        <input className={INPUT_CLS} type="number" value={form.stage_id ?? ''} onChange={set('stage_id')} required min={1} />
      </FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Amount ($)">
          <input className={INPUT_CLS} type="number" value={form.amount ?? ''} onChange={set('amount')} min={0} />
        </FormField>
        <FormField label="Probability (%)">
          <input className={INPUT_CLS} type="number" value={form.probability ?? ''} onChange={set('probability')} min={0} max={100} />
        </FormField>
      </div>
      <FormField label="Close Date">
        <input className={INPUT_CLS} type="date" value={form.close_date?.substring(0, 10) ?? ''} onChange={set('close_date')} />
      </FormField>
      <FormField label="Owner">
        <input className={INPUT_CLS} value={form.owner ?? ''} onChange={set('owner')} />
      </FormField>
      <FormField label="Description">
        <textarea
          className={INPUT_CLS + ' resize-none'}
          rows={3}
          value={form.description ?? ''}
          onChange={set('description')}
        />
      </FormField>
    </FormModal>
  )
}
