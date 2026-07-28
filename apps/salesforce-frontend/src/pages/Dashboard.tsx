import { useState } from 'react'
import {
  Building2,
  Users,
  TrendingUp,
  Activity,
  CloudLightning,
  Plus,
} from 'lucide-react'
import { format, parseISO } from 'date-fns'
import type { ColumnDef } from '@tanstack/react-table'
import { useMutation, useQueryClient } from '@tanstack/react-query'

import { usePollingData } from '../hooks/usePolling'
import {
  getAccounts,
  createAccount,
  updateAccount,
  deleteAccount,
  getContacts,
  createContact,
  updateContact,
  deleteContact,
  getOpportunities,
  createOpportunity,
  updateOpportunity,
  deleteOpportunity,
  getActivities,
  createActivity,
  updateActivity,
  deleteActivity,
} from '../api/salesforceApi'
import type { Account, Contact, Opportunity, Activity as ActivityType } from '../types'
import { StatCard } from '../components/StatCard'
import { LiveIndicator } from '../components/LiveIndicator'
import { LiveGrid } from '../components/DataGrid/LiveGrid'
import { AccountDetail } from '../components/DetailPanel/AccountDetail'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { AccountModal } from '../components/Modals/AccountModal'
import { ContactModal } from '../components/Modals/ContactModal'
import { OpportunityModal } from '../components/Modals/OpportunityModal'
import { ActivityModal } from '../components/Modals/ActivityModal'

// ─── Tab config ───────────────────────────────────────────────────────────────

type TabId = 'accounts' | 'contacts' | 'opportunities' | 'activities'

const TABS: { id: TabId; label: string; icon: React.ReactNode }[] = [
  { id: 'accounts', label: 'Accounts', icon: <Building2 size={15} /> },
  { id: 'contacts', label: 'Contacts', icon: <Users size={15} /> },
  { id: 'opportunities', label: 'Opportunities', icon: <TrendingUp size={15} /> },
  { id: 'activities', label: 'Activities', icon: <Activity size={15} /> },
]

// ─── Currency / date helpers ─────────────────────────────────────────────────

function usd(val?: number | null) {
  if (val == null) return '—'
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(val)
}

function fmtDate(val?: string | null) {
  if (!val) return '—'
  try {
    return format(parseISO(val), 'MMM d, yyyy')
  } catch {
    return val
  }
}

// ─── Column definitions ───────────────────────────────────────────────────────

const accountColumns: ColumnDef<Account, unknown>[] = [
  { accessorKey: 'name', header: 'Name' },
  { accessorKey: 'industry', header: 'Industry', cell: (i) => i.getValue<string>() ?? '—' },
  { accessorKey: 'billing_city', header: 'City', cell: (i) => i.getValue<string>() ?? '—' },
  {
    accessorKey: 'annual_revenue',
    header: 'Annual Revenue',
    cell: (i) => usd(i.getValue<number | undefined>()),
  },
  {
    accessorKey: 'employee_count',
    header: 'Employees',
    cell: (i) => i.getValue<number | undefined>()?.toLocaleString() ?? '—',
  },
]

const contactColumns: ColumnDef<Contact, unknown>[] = [
  {
    id: 'full_name',
    header: 'Name',
    cell: ({ row }) =>
      `${row.original.first_name} ${row.original.last_name}`,
  },
  { accessorKey: 'email', header: 'Email', cell: (i) => i.getValue<string>() ?? '—' },
  { accessorKey: 'title', header: 'Title', cell: (i) => i.getValue<string>() ?? '—' },
  { accessorKey: 'department', header: 'Department', cell: (i) => i.getValue<string>() ?? '—' },
  {
    accessorKey: 'is_primary',
    header: 'Primary',
    cell: (i) => (
      <span
        className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium ${
          i.getValue<boolean>()
            ? 'bg-green-100 text-green-700'
            : 'bg-gray-100 text-gray-500'
        }`}
      >
        {i.getValue<boolean>() ? 'Yes' : 'No'}
      </span>
    ),
  },
]

const opportunityColumns: ColumnDef<Opportunity, unknown>[] = [
  { accessorKey: 'name', header: 'Name' },
  { accessorKey: 'stage_id', header: 'Stage ID' },
  {
    accessorKey: 'amount',
    header: 'Amount',
    cell: (i) => usd(i.getValue<number | undefined>()),
  },
  { accessorKey: 'owner', header: 'Owner', cell: (i) => i.getValue<string>() ?? '—' },
  {
    accessorKey: 'close_date',
    header: 'Close Date',
    cell: (i) => fmtDate(i.getValue<string | undefined>()),
  },
  {
    accessorKey: 'probability',
    header: 'Probability',
    cell: (i) => {
      const v = i.getValue<number | undefined>()
      return v != null ? `${v}%` : '—'
    },
  },
]

const ACTIVITY_TYPE_COLORS: Record<ActivityType['type'], string> = {
  call: 'bg-blue-100 text-blue-700',
  email: 'bg-purple-100 text-purple-700',
  meeting: 'bg-amber-100 text-amber-700',
  note: 'bg-gray-100 text-gray-600',
}

const activityColumns: ColumnDef<ActivityType, unknown>[] = [
  {
    accessorKey: 'type',
    header: 'Type',
    cell: (i) => {
      const t = i.getValue<ActivityType['type']>()
      return (
        <span
          className={`inline-block px-2 py-0.5 rounded-full text-xs font-semibold capitalize ${ACTIVITY_TYPE_COLORS[t]}`}
        >
          {t}
        </span>
      )
    },
  },
  { accessorKey: 'subject', header: 'Subject' },
  { accessorKey: 'owner', header: 'Owner', cell: (i) => i.getValue<string>() ?? '—' },
  {
    accessorKey: 'activity_date',
    header: 'Date',
    cell: (i) => fmtDate(i.getValue<string | undefined>()),
  },
  {
    accessorKey: 'duration_minutes',
    header: 'Duration',
    cell: (i) => {
      const v = i.getValue<number | undefined>()
      return v != null ? `${v} min` : '—'
    },
  },
]

// ─── Toolbar button ───────────────────────────────────────────────────────────

function AddButton({ label, onClick }: { label: string; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white rounded-lg transition-colors hover:opacity-90"
      style={{ backgroundColor: '#00A1E0' }}
    >
      <Plus size={14} /> {label}
    </button>
  )
}

// ─── Dashboard ────────────────────────────────────────────────────────────────

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<TabId>('accounts')
  const [selectedAccount, setSelectedAccount] = useState<Account | null>(null)
  const queryClient = useQueryClient()

  // ── Modal state ──
  const [accountModal, setAccountModal] = useState<{ open: boolean; record: Account | null }>({ open: false, record: null })
  const [contactModal, setContactModal] = useState<{ open: boolean; record: Contact | null }>({ open: false, record: null })
  const [opportunityModal, setOpportunityModal] = useState<{ open: boolean; record: Opportunity | null }>({ open: false, record: null })
  const [activityModal, setActivityModal] = useState<{ open: boolean; record: ActivityType | null }>({ open: false, record: null })

  // ── Delete confirm state ──
  const [deleteTarget, setDeleteTarget] = useState<{
    type: 'account' | 'contact' | 'opportunity' | 'activity'
    id: string
    name: string
  } | null>(null)

  // ── Polling queries ──
  const accounts = usePollingData(['accounts'], () => getAccounts(1, 50))
  const contacts = usePollingData(['contacts'], () => getContacts(undefined, 1, 50))
  const opportunities = usePollingData(['opportunities'], () => getOpportunities(1, 50))
  const activities = usePollingData(['activities'], () => getActivities(1, 50))

  const accountData = accounts.data?.items ?? []
  const contactData = contacts.data?.items ?? []
  const opportunityData = opportunities.data?.items ?? []
  const activityData = activities.data?.items ?? []

  const isLive =
    !accounts.isError &&
    !contacts.isError &&
    !opportunities.isError &&
    !activities.isError

  const lastUpdated = accounts.dataUpdatedAt
    ? new Date(accounts.dataUpdatedAt)
    : undefined

  // ── Account mutations ──
  const createAccountMut = useMutation({
    mutationFn: createAccount,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['accounts'] })
      setAccountModal({ open: false, record: null })
    },
  })
  const updateAccountMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Account> }) => updateAccount(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['accounts'] })
      setAccountModal({ open: false, record: null })
    },
  })
  const deleteAccountMut = useMutation({
    mutationFn: deleteAccount,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['accounts'] })
      setDeleteTarget(null)
      if (selectedAccount && deleteTarget?.id === selectedAccount.id) {
        setSelectedAccount(null)
      }
    },
  })

  // ── Contact mutations ──
  const createContactMut = useMutation({
    mutationFn: createContact,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['contacts'] })
      setContactModal({ open: false, record: null })
    },
  })
  const updateContactMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Contact> }) => updateContact(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['contacts'] })
      setContactModal({ open: false, record: null })
    },
  })
  const deleteContactMut = useMutation({
    mutationFn: deleteContact,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['contacts'] })
      setDeleteTarget(null)
    },
  })

  // ── Opportunity mutations ──
  const createOpportunityMut = useMutation({
    mutationFn: createOpportunity,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['opportunities'] })
      setOpportunityModal({ open: false, record: null })
    },
  })
  const updateOpportunityMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Opportunity> }) => updateOpportunity(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['opportunities'] })
      setOpportunityModal({ open: false, record: null })
    },
  })
  const deleteOpportunityMut = useMutation({
    mutationFn: deleteOpportunity,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['opportunities'] })
      setDeleteTarget(null)
    },
  })

  // ── Activity mutations ──
  const createActivityMut = useMutation({
    mutationFn: createActivity,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['activities'] })
      setActivityModal({ open: false, record: null })
    },
  })
  const updateActivityMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<ActivityType> }) => updateActivity(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['activities'] })
      setActivityModal({ open: false, record: null })
    },
  })
  const deleteActivityMut = useMutation({
    mutationFn: deleteActivity,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['activities'] })
      setDeleteTarget(null)
    },
  })

  // ── Submit handlers ──
  const handleAccountSubmit = (data: Partial<Account>) => {
    if (accountModal.record) {
      updateAccountMut.mutate({ id: accountModal.record.id, data })
    } else {
      createAccountMut.mutate(data)
    }
  }

  const handleContactSubmit = (data: Partial<Contact>) => {
    if (contactModal.record) {
      updateContactMut.mutate({ id: contactModal.record.id, data })
    } else {
      createContactMut.mutate(data)
    }
  }

  const handleOpportunitySubmit = (data: Partial<Opportunity>) => {
    if (opportunityModal.record) {
      updateOpportunityMut.mutate({ id: opportunityModal.record.id, data })
    } else {
      createOpportunityMut.mutate(data)
    }
  }

  const handleActivitySubmit = (data: Partial<ActivityType>) => {
    if (activityModal.record) {
      updateActivityMut.mutate({ id: activityModal.record.id, data })
    } else {
      createActivityMut.mutate(data)
    }
  }

  const handleDeleteConfirm = () => {
    if (!deleteTarget) return
    if (deleteTarget.type === 'account') deleteAccountMut.mutate(deleteTarget.id)
    else if (deleteTarget.type === 'contact') deleteContactMut.mutate(deleteTarget.id)
    else if (deleteTarget.type === 'opportunity') deleteOpportunityMut.mutate(deleteTarget.id)
    else if (deleteTarget.type === 'activity') deleteActivityMut.mutate(deleteTarget.id)
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* ── Top header ── */}
      <header className="text-white shadow-md" style={{ backgroundColor: '#00A1E0' }}>
        <div className="max-w-screen-xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="bg-white/20 rounded-lg p-2">
              <CloudLightning size={22} className="text-white" />
            </div>
            <div>
              <h1 className="font-bold text-xl leading-tight tracking-tight">
                Salesforce CRM
              </h1>
              <p className="text-blue-100 text-xs font-medium">
                Simulation Dashboard
              </p>
            </div>
          </div>
          <LiveIndicator isLive={isLive} lastUpdated={lastUpdated} />
        </div>
      </header>

      <main className="max-w-screen-xl mx-auto px-6 py-6 space-y-6">
        {/* ── Stats row ── */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            title="Accounts"
            value={accounts.data?.total ?? '—'}
            icon={<Building2 size={20} />}
            color="bg-salesforce-500"
          />
          <StatCard
            title="Contacts"
            value={contacts.data?.total ?? '—'}
            icon={<Users size={20} />}
            color="bg-violet-500"
          />
          <StatCard
            title="Opportunities"
            value={opportunities.data?.total ?? '—'}
            icon={<TrendingUp size={20} />}
            color="bg-emerald-500"
          />
          <StatCard
            title="Activities"
            value={activities.data?.total ?? '—'}
            icon={<Activity size={20} />}
            color="bg-amber-500"
          />
        </div>

        {/* ── Tabs ── */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100">
          <div className="flex border-b border-gray-100 px-4 pt-4 gap-1">
            {TABS.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-1.5 px-4 py-2 rounded-t-lg text-sm font-medium transition-colors ${
                  activeTab === tab.id
                    ? 'text-salesforce-600 border-b-2 border-salesforce-500 bg-blue-50'
                    : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
                }`}
                style={activeTab === tab.id ? { color: '#00A1E0' } : {}}
              >
                {tab.icon}
                {tab.label}
              </button>
            ))}
          </div>

          <div className="p-4">
            {activeTab === 'accounts' && (
              <div>
                <div className="flex justify-end mb-3">
                  <AddButton
                    label="New Account"
                    onClick={() => setAccountModal({ open: true, record: null })}
                  />
                </div>
                <LiveGrid
                  data={accountData}
                  columns={accountColumns}
                  isLoading={accounts.isLoading}
                  onRowClick={(row) => setSelectedAccount(row)}
                  onEdit={(row) => setAccountModal({ open: true, record: row })}
                  onDelete={(row) => setDeleteTarget({ type: 'account', id: row.id, name: row.name })}
                />
              </div>
            )}
            {activeTab === 'contacts' && (
              <div>
                <div className="flex justify-end mb-3">
                  <AddButton
                    label="New Contact"
                    onClick={() => setContactModal({ open: true, record: null })}
                  />
                </div>
                <LiveGrid
                  data={contactData}
                  columns={contactColumns}
                  isLoading={contacts.isLoading}
                  onEdit={(row) => setContactModal({ open: true, record: row })}
                  onDelete={(row) =>
                    setDeleteTarget({
                      type: 'contact',
                      id: row.id,
                      name: `${row.first_name} ${row.last_name}`,
                    })
                  }
                />
              </div>
            )}
            {activeTab === 'opportunities' && (
              <div>
                <div className="flex justify-end mb-3">
                  <AddButton
                    label="New Opportunity"
                    onClick={() => setOpportunityModal({ open: true, record: null })}
                  />
                </div>
                <LiveGrid
                  data={opportunityData}
                  columns={opportunityColumns}
                  isLoading={opportunities.isLoading}
                  onEdit={(row) => setOpportunityModal({ open: true, record: row })}
                  onDelete={(row) =>
                    setDeleteTarget({ type: 'opportunity', id: row.id, name: row.name })
                  }
                />
              </div>
            )}
            {activeTab === 'activities' && (
              <div>
                <div className="flex justify-end mb-3">
                  <AddButton
                    label="New Activity"
                    onClick={() => setActivityModal({ open: true, record: null })}
                  />
                </div>
                <LiveGrid
                  data={activityData}
                  columns={activityColumns}
                  isLoading={activities.isLoading}
                  onEdit={(row) => setActivityModal({ open: true, record: row })}
                  onDelete={(row) =>
                    setDeleteTarget({ type: 'activity', id: row.id, name: row.subject })
                  }
                />
              </div>
            )}
          </div>
        </div>
      </main>

      {/* ── Account detail panel ── */}
      <AccountDetail
        account={selectedAccount}
        onClose={() => setSelectedAccount(null)}
        onEdit={(acc) => setAccountModal({ open: true, record: acc })}
        onDelete={(acc) => setDeleteTarget({ type: 'account', id: acc.id, name: acc.name })}
      />

      {/* ── Modals ── */}
      <AccountModal
        isOpen={accountModal.open}
        onClose={() => setAccountModal({ open: false, record: null })}
        onSubmit={handleAccountSubmit}
        isPending={createAccountMut.isPending || updateAccountMut.isPending}
        initial={accountModal.record}
      />
      <ContactModal
        isOpen={contactModal.open}
        onClose={() => setContactModal({ open: false, record: null })}
        onSubmit={handleContactSubmit}
        isPending={createContactMut.isPending || updateContactMut.isPending}
        initial={contactModal.record}
      />
      <OpportunityModal
        isOpen={opportunityModal.open}
        onClose={() => setOpportunityModal({ open: false, record: null })}
        onSubmit={handleOpportunitySubmit}
        isPending={createOpportunityMut.isPending || updateOpportunityMut.isPending}
        initial={opportunityModal.record}
      />
      <ActivityModal
        isOpen={activityModal.open}
        onClose={() => setActivityModal({ open: false, record: null })}
        onSubmit={handleActivitySubmit}
        isPending={createActivityMut.isPending || updateActivityMut.isPending}
        initial={activityModal.record}
      />

      {/* ── Delete confirm dialog ── */}
      <ConfirmDialog
        isOpen={!!deleteTarget}
        title={`Delete ${deleteTarget ? deleteTarget.type.charAt(0).toUpperCase() + deleteTarget.type.slice(1) : ''}`}
        message={`Are you sure you want to delete "${deleteTarget?.name}"? This cannot be undone.`}
        onConfirm={handleDeleteConfirm}
        onCancel={() => setDeleteTarget(null)}
        isPending={
          deleteAccountMut.isPending ||
          deleteContactMut.isPending ||
          deleteOpportunityMut.isPending ||
          deleteActivityMut.isPending
        }
      />
    </div>
  )
}
