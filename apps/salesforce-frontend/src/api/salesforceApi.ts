import type {
  Account,
  Contact,
  Opportunity,
  Activity,
  PipelineStage,
  PaginatedResponse,
} from '../types'

const BASE = '/api'

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText)
    throw new Error(`API error ${res.status}: ${text}`)
  }
  return res.json() as Promise<T>
}

// ─── Accounts ────────────────────────────────────────────────────────────────

export async function getAccounts(
  page = 1,
  size = 20,
): Promise<PaginatedResponse<Account>> {
  const res = await fetch(`${BASE}/accounts?page=${page}&size=${size}`)
  return handleResponse<PaginatedResponse<Account>>(res)
}

export async function getAccount(id: string): Promise<Account> {
  const res = await fetch(`${BASE}/accounts/${id}`)
  return handleResponse<Account>(res)
}

export async function createAccount(
  data: Partial<Account>,
): Promise<Account> {
  const res = await fetch(`${BASE}/accounts`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Account>(res)
}

export async function updateAccount(
  id: string,
  data: Partial<Account>,
): Promise<Account> {
  const res = await fetch(`${BASE}/accounts/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Account>(res)
}

export async function deleteAccount(id: string): Promise<void> {
  const res = await fetch(`${BASE}/accounts/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete account ${id}`)
}

// ─── Contacts ────────────────────────────────────────────────────────────────

export async function getContacts(
  accountId?: string,
  page = 1,
  size = 20,
): Promise<PaginatedResponse<Contact>> {
  const params = new URLSearchParams({ page: String(page), size: String(size) })
  if (accountId) params.set('account_id', accountId)
  const res = await fetch(`${BASE}/contacts?${params}`)
  return handleResponse<PaginatedResponse<Contact>>(res)
}

export async function createContact(
  data: Partial<Contact>,
): Promise<Contact> {
  const res = await fetch(`${BASE}/contacts`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Contact>(res)
}

export async function updateContact(
  id: string,
  data: Partial<Contact>,
): Promise<Contact> {
  const res = await fetch(`${BASE}/contacts/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Contact>(res)
}

// ─── Opportunities ────────────────────────────────────────────────────────────

export async function getOpportunities(
  page = 1,
  size = 20,
): Promise<PaginatedResponse<Opportunity>> {
  const res = await fetch(`${BASE}/opportunities?page=${page}&size=${size}`)
  return handleResponse<PaginatedResponse<Opportunity>>(res)
}

export async function createOpportunity(
  data: Partial<Opportunity>,
): Promise<Opportunity> {
  const res = await fetch(`${BASE}/opportunities`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Opportunity>(res)
}

export async function updateOpportunity(
  id: string,
  data: Partial<Opportunity>,
): Promise<Opportunity> {
  const res = await fetch(`${BASE}/opportunities/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Opportunity>(res)
}

// ─── Activities ───────────────────────────────────────────────────────────────

export async function getActivities(
  page = 1,
  size = 20,
): Promise<PaginatedResponse<Activity>> {
  const res = await fetch(`${BASE}/activities?page=${page}&size=${size}`)
  return handleResponse<PaginatedResponse<Activity>>(res)
}

export async function createActivity(data: Partial<Activity>): Promise<Activity> {
  const res = await fetch(`${BASE}/activities`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Activity>(res)
}

export async function updateActivity(id: string, data: Partial<Activity>): Promise<Activity> {
  const res = await fetch(`${BASE}/activities/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Activity>(res)
}

export async function deleteActivity(id: string): Promise<void> {
  const res = await fetch(`${BASE}/activities/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete activity ${id}`)
}

// ─── Pipeline Stages ─────────────────────────────────────────────────────────

export async function getPipelineStages(): Promise<PipelineStage[]> {
  const res = await fetch(`${BASE}/pipeline-stages`)
  return handleResponse<PipelineStage[]>(res)
}

// ─── Contacts (delete) ────────────────────────────────────────────────────────

export async function deleteContact(id: string): Promise<void> {
  const res = await fetch(`${BASE}/contacts/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete contact ${id}`)
}

// ─── Opportunities (delete) ───────────────────────────────────────────────────

export async function deleteOpportunity(id: string): Promise<void> {
  const res = await fetch(`${BASE}/opportunities/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete opportunity ${id}`)
}
