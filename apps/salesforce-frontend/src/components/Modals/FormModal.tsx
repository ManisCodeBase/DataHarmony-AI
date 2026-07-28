import { X } from 'lucide-react'

interface FormModalProps {
  isOpen: boolean
  title: string
  onClose: () => void
  onSubmit: (e: React.FormEvent) => void
  isPending: boolean
  children: React.ReactNode
  brandColor?: string
}

export function FormModal({
  isOpen,
  title,
  onClose,
  onSubmit,
  isPending,
  children,
  brandColor = '#00A1E0',
}: FormModalProps) {
  if (!isOpen) return null
  return (
    <>
      <div className="fixed inset-0 bg-black/40 z-50" onClick={onClose} />
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        <div className="bg-white rounded-xl shadow-2xl w-full max-w-lg max-h-[90vh] flex flex-col">
          <div
            className="flex items-center justify-between px-5 py-4 rounded-t-xl text-white flex-shrink-0"
            style={{ backgroundColor: brandColor }}
          >
            <h2 className="font-bold text-lg">{title}</h2>
            <button onClick={onClose} className="text-white/80 hover:text-white p-1 rounded">
              <X size={18} />
            </button>
          </div>
          <form onSubmit={onSubmit} className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
            {children}
            <div className="flex gap-3 justify-end pt-2 border-t border-gray-100">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200 transition-colors"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={isPending}
                className="px-4 py-2 text-sm font-medium text-white rounded-lg disabled:opacity-50 transition-colors"
                style={{ backgroundColor: brandColor }}
              >
                {isPending ? 'Saving…' : 'Save'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </>
  )
}
