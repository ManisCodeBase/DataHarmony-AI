import { useState, useEffect } from 'react'
import { FormModal } from './FormModal'
import { FormField, INPUT } from './FormField'
import type { Comment } from '../../types'

interface CommentModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Comment>) => void
  isPending: boolean
  initial?: Comment | null
}

export function CommentModal({ isOpen, onClose, onSubmit, isPending, initial }: CommentModalProps) {
  const [form, setForm] = useState<Partial<Comment>>({})

  useEffect(() => {
    setForm(initial ?? {})
  }, [initial, isOpen])

  const set =
    (key: keyof Comment) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value }))

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit(form)
  }

  return (
    <FormModal
      isOpen={isOpen}
      title={initial ? 'Edit Comment' : 'New Comment'}
      onClose={onClose}
      onSubmit={handleSubmit}
      isPending={isPending}
    >
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Issue ID" required>
          <input className={INPUT} value={form.issue_id ?? ''} onChange={set('issue_id')} required />
        </FormField>
        <FormField label="Author" required>
          <input className={INPUT} value={form.author ?? ''} onChange={set('author')} required placeholder="Your name" />
        </FormField>
      </div>
      <FormField label="Comment" required>
        <textarea
          className={INPUT + ' min-h-[120px] resize-y'}
          value={form.body ?? ''}
          onChange={set('body')}
          rows={5}
          required
          placeholder="Write your comment here…"
        />
      </FormField>
    </FormModal>
  )
}
