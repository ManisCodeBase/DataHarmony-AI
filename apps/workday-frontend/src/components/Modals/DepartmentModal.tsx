import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT } from './FormField'
import type { Department } from '../../types'

interface DepartmentModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Department>) => void
  isPending: boolean
  initial?: Department | null
}

export function DepartmentModal({ isOpen, onClose, onSubmit, isPending, initial }: DepartmentModalProps) {
  const [form, setForm] = useState<Partial<Department>>({ headcount: 0 })

  useEffect(() => {
    setForm(initial ?? { headcount: 0 })
  }, [initial, isOpen])

  const set = (key: keyof Department) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm(f => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      headcount: form.headcount != null && form.headcount !== ('' as unknown as number) ? Number(form.headcount) : 0,
      budget: form.budget != null && form.budget !== ('' as unknown as number) ? Number(form.budget) : undefined,
    })
  }

  return (
    <FormModal isOpen={isOpen} title={initial ? 'Edit Department' : 'New Department'} onClose={onClose} onSubmit={handleSubmit} isPending={isPending}>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Code" required><input className={INPUT} value={form.code ?? ''} onChange={set('code')} required /></FormField>
        <FormField label="Name" required><input className={INPUT} value={form.name ?? ''} onChange={set('name')} required /></FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Manager Name"><input className={INPUT} value={form.manager_name ?? ''} onChange={set('manager_name')} /></FormField>
        <FormField label="Location"><input className={INPUT} value={form.location ?? ''} onChange={set('location')} /></FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Headcount"><input className={INPUT} type="number" value={form.headcount ?? 0} onChange={set('headcount')} /></FormField>
        <FormField label="Budget ($)"><input className={INPUT} type="number" value={form.budget ?? ''} onChange={set('budget')} /></FormField>
      </div>
    </FormModal>
  )
}
