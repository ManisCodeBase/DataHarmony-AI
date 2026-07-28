import { X, Globe, Phone, MapPin, DollarSign, Users, Pencil, Trash2 } from 'lucide-react'
import { format, parseISO } from 'date-fns'
import type { Account } from '../../types'

interface AccountDetailProps {
  account: Account | null
  onClose: () => void
  onEdit?: (account: Account) => void
  onDelete?: (account: Account) => void
}

function Field({
  label,
  value,
  icon,
}: {
  label: string
  value?: string | number | null
  icon?: React.ReactNode
}) {
  if (value == null || value === '') return null
  return (
    <div className="flex flex-col gap-0.5">
      <span className="text-xs text-gray-400 font-medium uppercase tracking-wide">
        {label}
      </span>
      <div className="flex items-center gap-1.5 text-sm text-gray-800">
        {icon && <span className="text-gray-400">{icon}</span>}
        <span>{value}</span>
      </div>
    </div>
  )
}

export function AccountDetail({ account, onClose, onEdit, onDelete }: AccountDetailProps) {
  if (!account) return null

  const revenue =
    account.annual_revenue != null
      ? new Intl.NumberFormat('en-US', {
          style: 'currency',
          currency: 'USD',
          maximumFractionDigits: 0,
        }).format(account.annual_revenue)
      : undefined

  const created = account.created_at
    ? format(parseISO(account.created_at), 'MMM d, yyyy')
    : undefined

  const updated = account.updated_at
    ? format(parseISO(account.updated_at), 'MMM d, yyyy')
    : undefined

  const location = [account.billing_city, account.billing_country]
    .filter(Boolean)
    .join(', ')

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/20 z-40"
        onClick={onClose}
      />

      {/* Panel */}
      <aside className="fixed right-0 top-0 h-full w-96 bg-white shadow-2xl z-50 flex flex-col">
        {/* Header */}
        <div
          className="px-5 py-4 flex items-center justify-between"
          style={{ backgroundColor: '#00A1E0' }}
        >
          <div>
            <p className="text-xs text-blue-100 font-medium uppercase tracking-wide">
              Account
            </p>
            <h2 className="text-white font-bold text-lg leading-tight mt-0.5">
              {account.name}
            </h2>
          </div>
          <div className="flex items-center gap-1">
            {onEdit && (
              <button
                onClick={() => onEdit(account)}
                title="Edit"
                className="text-blue-100 hover:text-white p-1 rounded transition-colors"
              >
                <Pencil size={16} />
              </button>
            )}
            {onDelete && (
              <button
                onClick={() => onDelete(account)}
                title="Delete"
                className="text-blue-100 hover:text-red-200 p-1 rounded transition-colors"
              >
                <Trash2 size={16} />
              </button>
            )}
            <button
              onClick={onClose}
              className="text-blue-100 hover:text-white transition-colors p-1 rounded"
            >
              <X size={20} />
            </button>
          </div>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto px-5 py-5 space-y-5">
          {/* ID badge */}
          <div className="bg-gray-50 rounded-lg px-3 py-2">
            <span className="text-xs text-gray-400 font-medium">ID</span>
            <p className="text-xs text-gray-600 font-mono mt-0.5 break-all">
              {account.id}
            </p>
          </div>

          {/* Core fields */}
          <div className="grid grid-cols-1 gap-4">
            <Field label="Industry" value={account.industry} />
            <Field
              label="Location"
              value={location || undefined}
              icon={<MapPin size={13} />}
            />
            <Field
              label="Website"
              value={account.website}
              icon={<Globe size={13} />}
            />
            <Field
              label="Phone"
              value={account.phone}
              icon={<Phone size={13} />}
            />
          </div>

          <hr className="border-gray-100" />

          {/* Financials */}
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-green-50 rounded-lg px-3 py-3">
              <div className="flex items-center gap-1 text-green-700 mb-1">
                <DollarSign size={13} />
                <span className="text-xs font-semibold uppercase tracking-wide">
                  Revenue
                </span>
              </div>
              <p className="text-sm font-bold text-green-800">
                {revenue ?? '—'}
              </p>
            </div>
            <div className="bg-blue-50 rounded-lg px-3 py-3">
              <div className="flex items-center gap-1 text-blue-700 mb-1">
                <Users size={13} />
                <span className="text-xs font-semibold uppercase tracking-wide">
                  Employees
                </span>
              </div>
              <p className="text-sm font-bold text-blue-800">
                {account.employee_count?.toLocaleString() ?? '—'}
              </p>
            </div>
          </div>

          <hr className="border-gray-100" />

          {/* Timestamps */}
          <div className="grid grid-cols-2 gap-4">
            <Field label="Created" value={created} />
            <Field label="Last Updated" value={updated} />
          </div>
        </div>
      </aside>
    </>
  )
}
