import { useState, useEffect } from 'react'
import { Package, Warehouse, ShoppingCart, Truck, Plus } from 'lucide-react'
import type { ColumnDef } from '@tanstack/react-table'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { format } from 'date-fns'

import { StatCard } from '../components/StatCard'
import { LiveIndicator } from '../components/LiveIndicator'
import { LiveGrid } from '../components/DataGrid/LiveGrid'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { MaterialModal } from '../components/Modals/MaterialModal'
import { InventoryModal } from '../components/Modals/InventoryModal'
import { PurchaseOrderModal } from '../components/Modals/PurchaseOrderModal'
import { VendorModal } from '../components/Modals/VendorModal'
import { CostCenterModal } from '../components/Modals/CostCenterModal'
import { usePollingData } from '../hooks/usePolling'
import {
  getMaterials,
  getInventory,
  getPurchaseOrders,
  getVendors,
  getCostCenters,
  createMaterial,
  updateMaterial,
  deleteMaterial,
  createInventory,
  updateInventory,
  deleteInventory,
  createPurchaseOrder,
  updatePurchaseOrder,
  deletePurchaseOrder,
  createVendor,
  updateVendor,
  deleteVendor,
  createCostCenter,
  updateCostCenter,
  deleteCostCenter,
} from '../api/sapApi'
import type {
  Material,
  Inventory,
  Vendor,
  PurchaseOrder,
  CostCenter,
} from '../types'

const TABS = ['Materials', 'Inventory', 'Purchase Orders', 'Vendors', 'Cost Centers'] as const
type Tab = (typeof TABS)[number]

const BRAND = '#F0AB00'

function formatUSD(value?: number) {
  if (value == null) return '—'
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(value)
}

function formatDate(value?: string) {
  if (!value) return '—'
  try {
    return format(new Date(value), 'MMM d, yyyy')
  } catch {
    return value
  }
}

const STATUS_COLORS: Record<string, string> = {
  draft: 'bg-gray-100 text-gray-700',
  approved: 'bg-blue-100 text-blue-700',
  sent: 'bg-yellow-100 text-yellow-700',
  received: 'bg-green-100 text-green-700',
  cancelled: 'bg-red-100 text-red-700',
}

const materialColumns: ColumnDef<Material, unknown>[] = [
  { accessorKey: 'material_number', header: 'Material #' },
  { accessorKey: 'description', header: 'Description' },
  { accessorKey: 'category', header: 'Category', cell: ({ getValue }) => (getValue() as string) ?? '—' },
  { accessorKey: 'unit_of_measure', header: 'UoM' },
  {
    accessorKey: 'standard_price',
    header: 'Std Price',
    cell: ({ getValue }) => formatUSD(getValue() as number | undefined),
  },
  {
    accessorKey: 'is_active',
    header: 'Active',
    cell: ({ getValue }) => (
      <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${getValue() ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
        {getValue() ? 'Yes' : 'No'}
      </span>
    ),
  },
]

const inventoryColumns: ColumnDef<Inventory, unknown>[] = [
  { accessorKey: 'material_id', header: 'Material ID' },
  { accessorKey: 'warehouse', header: 'Warehouse' },
  { accessorKey: 'quantity_on_hand', header: 'Qty on Hand', cell: ({ getValue }) => (getValue() as number).toLocaleString() },
  { accessorKey: 'quantity_reserved', header: 'Qty Reserved', cell: ({ getValue }) => (getValue() as number).toLocaleString() },
  { accessorKey: 'reorder_point', header: 'Reorder Point', cell: ({ getValue }) => (getValue() as number | undefined)?.toLocaleString() ?? '—' },
  { accessorKey: 'updated_at', header: 'Last Updated', cell: ({ getValue }) => formatDate(getValue() as string) },
]

const purchaseOrderColumns: ColumnDef<PurchaseOrder, unknown>[] = [
  { accessorKey: 'po_number', header: 'PO Number' },
  { accessorKey: 'vendor_id', header: 'Vendor ID' },
  {
    accessorKey: 'status',
    header: 'Status',
    cell: ({ getValue }) => {
      const status = getValue() as string
      return (
        <span className={`px-2 py-0.5 rounded-full text-xs font-medium capitalize ${STATUS_COLORS[status] ?? 'bg-gray-100 text-gray-700'}`}>
          {status}
        </span>
      )
    },
  },
  { accessorKey: 'total_amount', header: 'Total Amount', cell: ({ getValue }) => formatUSD(getValue() as number | undefined) },
  { accessorKey: 'order_date', header: 'Order Date', cell: ({ getValue }) => formatDate(getValue() as string) },
  { accessorKey: 'currency', header: 'Currency' },
]

const vendorColumns: ColumnDef<Vendor, unknown>[] = [
  { accessorKey: 'name', header: 'Vendor Name' },
  { accessorKey: 'code', header: 'Code' },
  { accessorKey: 'country', header: 'Country', cell: ({ getValue }) => (getValue() as string) ?? '—' },
  { accessorKey: 'payment_terms', header: 'Payment Terms', cell: ({ getValue }) => (getValue() as string) ?? '—' },
  {
    accessorKey: 'is_active',
    header: 'Active',
    cell: ({ getValue }) => (
      <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${getValue() ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
        {getValue() ? 'Yes' : 'No'}
      </span>
    ),
  },
  { accessorKey: 'city', header: 'City', cell: ({ getValue }) => (getValue() as string) ?? '—' },
]

const costCenterColumns: ColumnDef<CostCenter, unknown>[] = [
  { accessorKey: 'code', header: 'Code' },
  { accessorKey: 'name', header: 'Name' },
  { accessorKey: 'department', header: 'Department', cell: ({ getValue }) => (getValue() as string) ?? '—' },
  { accessorKey: 'budget', header: 'Budget', cell: ({ getValue }) => formatUSD(getValue() as number | undefined) },
  { accessorKey: 'spent', header: 'Spent', cell: ({ getValue }) => formatUSD(getValue() as number) },
  {
    id: 'utilization',
    header: 'Utilization',
    cell: ({ row }) => {
      const budget = row.original.budget
      const spent = row.original.spent
      if (!budget) return '—'
      const pct = Math.round((spent / budget) * 100)
      return (
        <div className="flex items-center gap-2">
          <div className="flex-1 bg-gray-200 rounded-full h-1.5 w-20">
            <div
              className={`h-1.5 rounded-full ${pct > 90 ? 'bg-red-500' : pct > 70 ? 'bg-amber-400' : 'bg-green-500'}`}
              style={{ width: `${Math.min(pct, 100)}%` }}
            />
          </div>
          <span className="text-xs text-gray-500">{pct}%</span>
        </div>
      )
    },
  },
]

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<Tab>('Materials')
  const [lastUpdated, setLastUpdated] = useState<Date>(new Date())

  const queryClient = useQueryClient()

  // ── Modal state ──────────────────────────────────────────────────────────────
  const [materialModal, setMaterialModal] = useState<{ open: boolean; record: Material | null }>({ open: false, record: null })
  const [inventoryModal, setInventoryModal] = useState<{ open: boolean; record: Inventory | null }>({ open: false, record: null })
  const [poModal, setPoModal] = useState<{ open: boolean; record: PurchaseOrder | null }>({ open: false, record: null })
  const [vendorModal, setVendorModal] = useState<{ open: boolean; record: Vendor | null }>({ open: false, record: null })
  const [ccModal, setCcModal] = useState<{ open: boolean; record: CostCenter | null }>({ open: false, record: null })
  const [deleteTarget, setDeleteTarget] = useState<{ type: string; id: string; name: string } | null>(null)

  // ── Queries ──────────────────────────────────────────────────────────────────
  const materialsQuery = usePollingData(['materials'], () => getMaterials(1, 100), 3000)
  const inventoryQuery = usePollingData(['inventory'], () => getInventory(1, 100), 3000)
  const purchaseOrdersQuery = usePollingData(['purchase-orders'], () => getPurchaseOrders(1, 100), 3000)
  const vendorsQuery = usePollingData(['vendors'], () => getVendors(1, 100), 3000)
  const costCentersQuery = usePollingData(['cost-centers'], () => getCostCenters(1, 100), 3000)

  const isAnyFetching =
    materialsQuery.isFetching ||
    inventoryQuery.isFetching ||
    purchaseOrdersQuery.isFetching ||
    vendorsQuery.isFetching ||
    costCentersQuery.isFetching

  useEffect(() => {
    if (!isAnyFetching) setLastUpdated(new Date())
  }, [materialsQuery.dataUpdatedAt, isAnyFetching])

  const isLive = !materialsQuery.isError

  // ── Material mutations ───────────────────────────────────────────────────────
  const createMaterialMut = useMutation({
    mutationFn: createMaterial,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['materials'] }); setMaterialModal({ open: false, record: null }) },
  })
  const updateMaterialMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Material> }) => updateMaterial(id, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['materials'] }); setMaterialModal({ open: false, record: null }) },
  })
  const deleteMaterialMut = useMutation({
    mutationFn: deleteMaterial,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['materials'] }); setDeleteTarget(null) },
  })

  // ── Inventory mutations ──────────────────────────────────────────────────────
  const createInventoryMut = useMutation({
    mutationFn: createInventory,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['inventory'] }); setInventoryModal({ open: false, record: null }) },
  })
  const updateInventoryMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Inventory> }) => updateInventory(id, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['inventory'] }); setInventoryModal({ open: false, record: null }) },
  })
  const deleteInventoryMut = useMutation({
    mutationFn: deleteInventory,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['inventory'] }); setDeleteTarget(null) },
  })

  // ── Purchase Order mutations ─────────────────────────────────────────────────
  const createPOMut = useMutation({
    mutationFn: createPurchaseOrder,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['purchase-orders'] }); setPoModal({ open: false, record: null }) },
  })
  const updatePOMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<PurchaseOrder> }) => updatePurchaseOrder(id, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['purchase-orders'] }); setPoModal({ open: false, record: null }) },
  })
  const deletePOMut = useMutation({
    mutationFn: deletePurchaseOrder,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['purchase-orders'] }); setDeleteTarget(null) },
  })

  // ── Vendor mutations ─────────────────────────────────────────────────────────
  const createVendorMut = useMutation({
    mutationFn: createVendor,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['vendors'] }); setVendorModal({ open: false, record: null }) },
  })
  const updateVendorMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Vendor> }) => updateVendor(id, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['vendors'] }); setVendorModal({ open: false, record: null }) },
  })
  const deleteVendorMut = useMutation({
    mutationFn: deleteVendor,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['vendors'] }); setDeleteTarget(null) },
  })

  // ── Cost Center mutations ────────────────────────────────────────────────────
  const createCCMut = useMutation({
    mutationFn: createCostCenter,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['cost-centers'] }); setCcModal({ open: false, record: null }) },
  })
  const updateCCMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<CostCenter> }) => updateCostCenter(id, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['cost-centers'] }); setCcModal({ open: false, record: null }) },
  })
  const deleteCCMut = useMutation({
    mutationFn: deleteCostCenter,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['cost-centers'] }); setDeleteTarget(null) },
  })

  // ── Submit handlers ──────────────────────────────────────────────────────────
  const handleMaterialSubmit = (data: Partial<Material>) => {
    if (materialModal.record) updateMaterialMut.mutate({ id: materialModal.record.id, data })
    else createMaterialMut.mutate(data)
  }

  const handleInventorySubmit = (data: Partial<Inventory>) => {
    if (inventoryModal.record) updateInventoryMut.mutate({ id: inventoryModal.record.id, data })
    else createInventoryMut.mutate(data)
  }

  const handlePOSubmit = (data: Partial<PurchaseOrder>) => {
    if (poModal.record) updatePOMut.mutate({ id: poModal.record.id, data })
    else createPOMut.mutate(data)
  }

  const handleVendorSubmit = (data: Partial<Vendor>) => {
    if (vendorModal.record) updateVendorMut.mutate({ id: vendorModal.record.id, data })
    else createVendorMut.mutate(data)
  }

  const handleCCSubmit = (data: Partial<CostCenter>) => {
    if (ccModal.record) updateCCMut.mutate({ id: ccModal.record.id, data })
    else createCCMut.mutate(data)
  }

  const handleDeleteConfirm = () => {
    if (!deleteTarget) return
    const id = deleteTarget.id
    if (deleteTarget.type === 'material') deleteMaterialMut.mutate(id)
    else if (deleteTarget.type === 'inventory') deleteInventoryMut.mutate(id)
    else if (deleteTarget.type === 'po') deletePOMut.mutate(id)
    else if (deleteTarget.type === 'vendor') deleteVendorMut.mutate(id)
    else if (deleteTarget.type === 'cost_center') deleteCCMut.mutate(id)
  }

  const isDeletePending =
    deleteMaterialMut.isPending ||
    deleteInventoryMut.isPending ||
    deletePOMut.isPending ||
    deleteVendorMut.isPending ||
    deleteCCMut.isPending

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header style={{ backgroundColor: BRAND }} className="shadow-sm">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="bg-white/20 rounded-lg p-2">
              <Package className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">SAP ERP Simulation</h1>
              <p className="text-xs text-white/80">Enterprise Resource Planning · Live Demo</p>
            </div>
          </div>
          <LiveIndicator isLive={isLive} lastUpdated={lastUpdated} />
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-6 space-y-6">
        {/* Stat Cards */}
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          <StatCard
            title="Materials"
            value={materialsQuery.data?.total ?? '—'}
            icon={<Package className="w-5 h-5" />}
            color="bg-amber-500"
          />
          <StatCard
            title="Inventory Records"
            value={inventoryQuery.data?.total ?? '—'}
            icon={<Warehouse className="w-5 h-5" />}
            color="bg-orange-500"
          />
          <StatCard
            title="Purchase Orders"
            value={purchaseOrdersQuery.data?.total ?? '—'}
            icon={<ShoppingCart className="w-5 h-5" />}
            color="bg-yellow-600"
          />
          <StatCard
            title="Vendors"
            value={vendorsQuery.data?.total ?? '—'}
            icon={<Truck className="w-5 h-5" />}
            color="bg-amber-700"
          />
        </div>

        {/* Tabs */}
        <div className="border-b border-gray-200">
          <nav className="-mb-px flex gap-1">
            {TABS.map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-4 py-2.5 text-sm font-medium rounded-t-lg border-b-2 transition-colors ${
                  activeTab === tab
                    ? 'border-amber-500 text-amber-700 bg-amber-50'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:bg-gray-50'
                }`}
              >
                {tab}
              </button>
            ))}
          </nav>
        </div>

        {/* Tab Content */}
        <div>
          {activeTab === 'Materials' && (
            <div>
              <div className="flex justify-end mb-3">
                <button
                  onClick={() => setMaterialModal({ open: true, record: null })}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white rounded-lg"
                  style={{ backgroundColor: BRAND }}
                >
                  <Plus size={14} /> New Material
                </button>
              </div>
              <LiveGrid<Material>
                data={materialsQuery.data?.items ?? []}
                columns={materialColumns}
                isLoading={materialsQuery.isLoading}
                onEdit={(row) => setMaterialModal({ open: true, record: row })}
                onDelete={(row) => setDeleteTarget({ type: 'material', id: row.id, name: row.description })}
              />
            </div>
          )}
          {activeTab === 'Inventory' && (
            <div>
              <div className="flex justify-end mb-3">
                <button
                  onClick={() => setInventoryModal({ open: true, record: null })}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white rounded-lg"
                  style={{ backgroundColor: BRAND }}
                >
                  <Plus size={14} /> New Record
                </button>
              </div>
              <LiveGrid<Inventory>
                data={inventoryQuery.data?.items ?? []}
                columns={inventoryColumns}
                isLoading={inventoryQuery.isLoading}
                onEdit={(row) => setInventoryModal({ open: true, record: row })}
                onDelete={(row) => setDeleteTarget({ type: 'inventory', id: row.id, name: `${row.material_id} / ${row.warehouse}` })}
              />
            </div>
          )}
          {activeTab === 'Purchase Orders' && (
            <div>
              <div className="flex justify-end mb-3">
                <button
                  onClick={() => setPoModal({ open: true, record: null })}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white rounded-lg"
                  style={{ backgroundColor: BRAND }}
                >
                  <Plus size={14} /> New PO
                </button>
              </div>
              <LiveGrid<PurchaseOrder>
                data={purchaseOrdersQuery.data?.items ?? []}
                columns={purchaseOrderColumns}
                isLoading={purchaseOrdersQuery.isLoading}
                onEdit={(row) => setPoModal({ open: true, record: row })}
                onDelete={(row) => setDeleteTarget({ type: 'po', id: row.id, name: row.po_number })}
              />
            </div>
          )}
          {activeTab === 'Vendors' && (
            <div>
              <div className="flex justify-end mb-3">
                <button
                  onClick={() => setVendorModal({ open: true, record: null })}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white rounded-lg"
                  style={{ backgroundColor: BRAND }}
                >
                  <Plus size={14} /> New Vendor
                </button>
              </div>
              <LiveGrid<Vendor>
                data={vendorsQuery.data?.items ?? []}
                columns={vendorColumns}
                isLoading={vendorsQuery.isLoading}
                onEdit={(row) => setVendorModal({ open: true, record: row })}
                onDelete={(row) => setDeleteTarget({ type: 'vendor', id: row.id, name: row.name })}
              />
            </div>
          )}
          {activeTab === 'Cost Centers' && (
            <div>
              <div className="flex justify-end mb-3">
                <button
                  onClick={() => setCcModal({ open: true, record: null })}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white rounded-lg"
                  style={{ backgroundColor: BRAND }}
                >
                  <Plus size={14} /> New Cost Center
                </button>
              </div>
              <LiveGrid<CostCenter>
                data={costCentersQuery.data?.items ?? []}
                columns={costCenterColumns}
                isLoading={costCentersQuery.isLoading}
                onEdit={(row) => setCcModal({ open: true, record: row })}
                onDelete={(row) => setDeleteTarget({ type: 'cost_center', id: row.id, name: row.name })}
              />
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="text-center text-xs text-gray-400 pb-4">
          SAP ERP Simulation · Port 3002 · Polling every 3s
          {isAnyFetching && <span className="ml-2 text-amber-500">· Refreshing…</span>}
        </div>
      </main>

      {/* ── Modals ─────────────────────────────────────────────────────────────── */}
      <MaterialModal
        isOpen={materialModal.open}
        onClose={() => setMaterialModal({ open: false, record: null })}
        onSubmit={handleMaterialSubmit}
        isPending={createMaterialMut.isPending || updateMaterialMut.isPending}
        initial={materialModal.record}
      />
      <InventoryModal
        isOpen={inventoryModal.open}
        onClose={() => setInventoryModal({ open: false, record: null })}
        onSubmit={handleInventorySubmit}
        isPending={createInventoryMut.isPending || updateInventoryMut.isPending}
        initial={inventoryModal.record}
      />
      <PurchaseOrderModal
        isOpen={poModal.open}
        onClose={() => setPoModal({ open: false, record: null })}
        onSubmit={handlePOSubmit}
        isPending={createPOMut.isPending || updatePOMut.isPending}
        initial={poModal.record}
      />
      <VendorModal
        isOpen={vendorModal.open}
        onClose={() => setVendorModal({ open: false, record: null })}
        onSubmit={handleVendorSubmit}
        isPending={createVendorMut.isPending || updateVendorMut.isPending}
        initial={vendorModal.record}
      />
      <CostCenterModal
        isOpen={ccModal.open}
        onClose={() => setCcModal({ open: false, record: null })}
        onSubmit={handleCCSubmit}
        isPending={createCCMut.isPending || updateCCMut.isPending}
        initial={ccModal.record}
      />

      {/* ── Delete Confirm ──────────────────────────────────────────────────────── */}
      <ConfirmDialog
        isOpen={deleteTarget !== null}
        title="Delete Record"
        message={deleteTarget ? `Are you sure you want to delete "${deleteTarget.name}"? This action cannot be undone.` : ''}
        onConfirm={handleDeleteConfirm}
        onCancel={() => setDeleteTarget(null)}
        isPending={isDeletePending}
      />
    </div>
  )
}
