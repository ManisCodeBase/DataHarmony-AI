import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT, SELECT } from './FormField'
import type { Sprint } from '../../types'

interface SprintModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Sprint>) => void
  isPending: boolean
  initial?: Sprint | null
}

export function SprintModal({ isOpen, onClose, onSubmit, isPending, initial }: SprintModalProps) {
  const [form, setForm] = useState<Partial<Sprint>>({ status: 'planning' })

  useEffect(() => {
    setForm(initial ?? { status: 'planning' })
  }, [initial, isOpen])

  const set =
    (key: keyof Sprint) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      start_date: form.start_date ? new Date(form.start_date as string).toISOString() : undefined,
      end_date: form.end_date ? new Date(form.end_date as string).toISOString() : undefined,
    })
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? `Edit ${initial.name}` : 'New Sprint'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Project ID" required>
          <input className={INPUT} value={form.project_id ?? ''} onChange={set('project_id')} required />
        </FormField>
        <FormField label="Sprint Name" required>
          <input className={INPUT} value={form.name ?? ''} onChange={set('name')} required />
        </FormField>
      </div>
      <FormField label="Status">
        <select className={SELECT} value={form.status ?? 'planning'} onChange={set('status')}>
          <option value="planning">Planning</option>
          <option value="active">Active</option>
          <option value="completed">Completed</option>
        </select>
      </FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Start Date">
          <input
            className={INPUT}
            type="date"
            value={form.start_date ? String(form.start_date).slice(0, 10) : ''}
            onChange={set('start_date')}
          />
        </FormField>
        <FormField label="End Date">
          <input
            className={INPUT}
            type="date"
            value={form.end_date ? String(form.end_date).slice(0, 10) : ''}
            onChange={set('end_date')}
          />
        </FormField>
      </div>
      <FormField label="Goal">
        <textarea
          className={INPUT + ' min-h-[80px] resize-y'}
          value={form.goal ?? ''}
          onChange={set('goal')}
          rows={3}
          placeholder="What will the team accomplish this sprint?"
        />
      </FormField>
    </FormModal>
  )
}
