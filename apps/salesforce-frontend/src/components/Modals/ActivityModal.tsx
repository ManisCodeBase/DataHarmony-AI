import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT_CLS } from './FormField'
import type { Activity } from '../../types'

interface ActivityModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Activity>) => void
  isPending: boolean
  initial?: Activity | null
}

const ACTIVITY_TYPES: Activity['type'][] = ['call', 'email', 'meeting', 'note']

export function ActivityModal({ isOpen, onClose, onSubmit, isPending, initial }: ActivityModalProps) {
  const [form, setForm] = useState<Partial<Activity>>({ type: 'call' })

  useEffect(() => {
    setForm(initial ?? { type: 'call' })
  }, [initial, isOpen])

  const set = (key: keyof Activity) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm(f => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      duration_minutes: form.duration_minutes ? Number(form.duration_minutes) : undefined,
      activity_date: form.activity_date ? new Date(form.activity_date).toISOString() : undefined,
    })
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? 'Edit Activity' : 'New Activity'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <FormField label="Type" required>
        <select
          className={INPUT_CLS}
          value={form.type ?? 'call'}
          onChange={e => setForm(f => ({ ...f, type: e.target.value as Activity['type'] }))}
          required
        >
          {ACTIVITY_TYPES.map(t => (
            <option key={t} value={t} className="capitalize">{t.charAt(0).toUpperCase() + t.slice(1)}</option>
          ))}
        </select>
      </FormField>
      <FormField label="Subject" required>
        <input className={INPUT_CLS} value={form.subject ?? ''} onChange={set('subject')} required />
      </FormField>
      <FormField label="Opportunity ID">
        <input className={INPUT_CLS} value={form.opportunity_id ?? ''} onChange={set('opportunity_id')} placeholder="Enter opportunity ID" />
      </FormField>
      <FormField label="Contact ID">
        <input className={INPUT_CLS} value={form.contact_id ?? ''} onChange={set('contact_id')} placeholder="Enter contact ID" />
      </FormField>
      <FormField label="Activity Date">
        <input
          className={INPUT_CLS}
          type="datetime-local"
          value={form.activity_date ? form.activity_date.substring(0, 16) : ''}
          onChange={set('activity_date')}
        />
      </FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Duration (minutes)">
          <input className={INPUT_CLS} type="number" value={form.duration_minutes ?? ''} onChange={set('duration_minutes')} min={0} />
        </FormField>
        <FormField label="Owner">
          <input className={INPUT_CLS} value={form.owner ?? ''} onChange={set('owner')} />
        </FormField>
      </div>
    </FormModal>
  )
}
