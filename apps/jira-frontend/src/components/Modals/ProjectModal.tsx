import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT, SELECT } from './FormField'
import type { Project } from '../../types'

interface ProjectModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Project>) => void
  isPending: boolean
  initial?: Project | null
}

export function ProjectModal({ isOpen, onClose, onSubmit, isPending, initial }: ProjectModalProps) {
  const [form, setForm] = useState<Partial<Project>>({
    project_type: 'software',
    is_active: true,
  })

  useEffect(() => {
    setForm(initial ?? { project_type: 'software', is_active: true })
  }, [initial, isOpen])

  const set =
    (key: keyof Project) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit(form)
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? `Edit ${initial.name}` : 'New Project'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Key" required>
          <input
            className={INPUT}
            value={form.key ?? ''}
            onChange={set('key')}
            maxLength={10}
            required
            placeholder="e.g. PROJ"
          />
        </FormField>
        <FormField label="Name" required>
          <input className={INPUT} value={form.name ?? ''} onChange={set('name')} required />
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Lead">
          <input className={INPUT} value={form.lead ?? ''} onChange={set('lead')} placeholder="Team lead name" />
        </FormField>
        <FormField label="Project Type">
          <select className={SELECT} value={form.project_type ?? 'software'} onChange={set('project_type')}>
            <option value="software">Software</option>
            <option value="business">Business</option>
            <option value="ops">Ops</option>
          </select>
        </FormField>
      </div>
      <FormField label="Description">
        <textarea
          className={INPUT + ' min-h-[80px] resize-y'}
          value={form.description ?? ''}
          onChange={set('description')}
          rows={3}
        />
      </FormField>
      <label className="flex items-center gap-2 cursor-pointer">
        <input
          type="checkbox"
          checked={form.is_active ?? true}
          onChange={(e) => setForm((f) => ({ ...f, is_active: e.target.checked }))}
          className="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-200"
        />
        <span className="text-sm font-medium text-gray-700">Active project</span>
      </label>
    </FormModal>
  )
}
