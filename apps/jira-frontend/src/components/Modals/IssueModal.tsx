import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT, SELECT } from './FormField'
import type { Issue } from '../../types'

interface IssueModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Issue>) => void
  isPending: boolean
  initial?: Issue | null
}

export function IssueModal({ isOpen, onClose, onSubmit, isPending, initial }: IssueModalProps) {
  const [form, setForm] = useState<Partial<Issue>>({ issue_type: 'task', status: 'todo', priority: 'medium' })

  useEffect(() => {
    setForm(initial ?? { issue_type: 'task', status: 'todo', priority: 'medium' })
  }, [initial, isOpen])

  const set =
    (key: keyof Issue) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      ...form,
      story_points:
        form.story_points != null && form.story_points !== ('' as unknown as number)
          ? Number(form.story_points)
          : undefined,
      due_date: form.due_date ? new Date(form.due_date as string).toISOString() : undefined,
    })
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? `Edit ${initial.issue_key}` : 'New Issue'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <FormField label="Project ID" required>
        <input className={INPUT} value={form.project_id ?? ''} onChange={set('project_id')} required />
      </FormField>
      <FormField label="Title" required>
        <input className={INPUT} value={form.title ?? ''} onChange={set('title')} required />
      </FormField>
      <div className="grid grid-cols-3 gap-3">
        <FormField label="Type">
          <select className={SELECT} value={form.issue_type ?? 'task'} onChange={set('issue_type')}>
            <option value="task">Task</option>
            <option value="story">Story</option>
            <option value="bug">Bug</option>
            <option value="epic">Epic</option>
            <option value="subtask">Subtask</option>
          </select>
        </FormField>
        <FormField label="Status">
          <select className={SELECT} value={form.status ?? 'todo'} onChange={set('status')}>
            <option value="todo">To Do</option>
            <option value="in_progress">In Progress</option>
            <option value="in_review">In Review</option>
            <option value="done">Done</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </FormField>
        <FormField label="Priority">
          <select className={SELECT} value={form.priority ?? 'medium'} onChange={set('priority')}>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Assignee">
          <input className={INPUT} value={form.assignee ?? ''} onChange={set('assignee')} />
        </FormField>
        <FormField label="Reporter">
          <input className={INPUT} value={form.reporter ?? ''} onChange={set('reporter')} />
        </FormField>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Sprint ID">
          <input className={INPUT} value={form.sprint_id ?? ''} onChange={set('sprint_id')} />
        </FormField>
        <FormField label="Story Points">
          <input
            className={INPUT}
            type="number"
            min="0"
            value={form.story_points ?? ''}
            onChange={set('story_points')}
          />
        </FormField>
      </div>
      <FormField label="Due Date">
        <input
          className={INPUT}
          type="date"
          value={form.due_date ? String(form.due_date).slice(0, 10) : ''}
          onChange={set('due_date')}
        />
      </FormField>
      <FormField label="Description">
        <textarea
          className={INPUT + ' min-h-[80px] resize-y'}
          value={form.description ?? ''}
          onChange={set('description')}
          rows={3}
        />
      </FormField>
    </FormModal>
  )
}
