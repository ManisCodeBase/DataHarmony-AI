import type { Project, Sprint, Issue, Comment, PaginatedResponse } from '../types'

const BASE = '/api'

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText)
    throw new Error(`API error ${res.status}: ${text}`)
  }
  return res.json() as Promise<T>
}

// ─── Projects ────────────────────────────────────────────────────────────────

export async function getProjects(page = 1, size = 50): Promise<PaginatedResponse<Project>> {
  const res = await fetch(`${BASE}/projects?page=${page}&size=${size}`)
  return handleResponse<PaginatedResponse<Project>>(res)
}

export async function getProject(id: string): Promise<Project> {
  const res = await fetch(`${BASE}/projects/${id}`)
  return handleResponse<Project>(res)
}

export async function createProject(data: Partial<Project>): Promise<Project> {
  const res = await fetch(`${BASE}/projects`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Project>(res)
}

export async function updateProject(id: string, data: Partial<Project>): Promise<Project> {
  const res = await fetch(`${BASE}/projects/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Project>(res)
}

export async function deleteProject(id: string): Promise<void> {
  const res = await fetch(`${BASE}/projects/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete project ${id}`)
}

// ─── Issues ──────────────────────────────────────────────────────────────────

export async function getIssues(
  params: {
    page?: number; size?: number; project_id?: string; sprint_id?: string
    status?: string; priority?: string; assignee?: string; issue_type?: string
  } = {},
): Promise<PaginatedResponse<Issue>> {
  const p = new URLSearchParams()
  p.set('page', String(params.page ?? 1))
  p.set('size', String(params.size ?? 100))
  if (params.project_id) p.set('project_id', params.project_id)
  if (params.sprint_id) p.set('sprint_id', params.sprint_id)
  if (params.status) p.set('status', params.status)
  if (params.priority) p.set('priority', params.priority)
  if (params.assignee) p.set('assignee', params.assignee)
  if (params.issue_type) p.set('issue_type', params.issue_type)
  const res = await fetch(`${BASE}/issues?${p}`)
  return handleResponse<PaginatedResponse<Issue>>(res)
}

export async function getIssue(id: string): Promise<Issue> {
  const res = await fetch(`${BASE}/issues/${id}`)
  return handleResponse<Issue>(res)
}

export async function createIssue(data: Partial<Issue> & { project_id: string; title: string }): Promise<Issue> {
  const res = await fetch(`${BASE}/issues`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Issue>(res)
}

export async function updateIssue(id: string, data: Partial<Issue>): Promise<Issue> {
  const res = await fetch(`${BASE}/issues/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Issue>(res)
}

export async function deleteIssue(id: string): Promise<void> {
  const res = await fetch(`${BASE}/issues/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete issue ${id}`)
}

// ─── Sprints ─────────────────────────────────────────────────────────────────

export async function getSprints(
  params: { page?: number; size?: number; project_id?: string; status?: string } = {},
): Promise<PaginatedResponse<Sprint>> {
  const p = new URLSearchParams()
  p.set('page', String(params.page ?? 1))
  p.set('size', String(params.size ?? 50))
  if (params.project_id) p.set('project_id', params.project_id)
  if (params.status) p.set('status', params.status)
  const res = await fetch(`${BASE}/sprints?${p}`)
  return handleResponse<PaginatedResponse<Sprint>>(res)
}

export async function createSprint(data: Partial<Sprint> & { project_id: string; name: string }): Promise<Sprint> {
  const res = await fetch(`${BASE}/sprints`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Sprint>(res)
}

export async function updateSprint(id: string, data: Partial<Sprint>): Promise<Sprint> {
  const res = await fetch(`${BASE}/sprints/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Sprint>(res)
}

export async function deleteSprint(id: string): Promise<void> {
  const res = await fetch(`${BASE}/sprints/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete sprint ${id}`)
}

// ─── Comments ────────────────────────────────────────────────────────────────

export async function getComments(
  params: { page?: number; size?: number; issue_id?: string } = {},
): Promise<PaginatedResponse<Comment>> {
  const p = new URLSearchParams()
  p.set('page', String(params.page ?? 1))
  p.set('size', String(params.size ?? 50))
  if (params.issue_id) p.set('issue_id', params.issue_id)
  const res = await fetch(`${BASE}/comments?${p}`)
  return handleResponse<PaginatedResponse<Comment>>(res)
}

export async function createComment(data: { issue_id: string; author: string; body: string }): Promise<Comment> {
  const res = await fetch(`${BASE}/comments`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Comment>(res)
}

export async function updateComment(id: string, data: Partial<Comment>): Promise<Comment> {
  const res = await fetch(`${BASE}/comments/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<Comment>(res)
}

export async function deleteComment(id: string): Promise<void> {
  const res = await fetch(`${BASE}/comments/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`Failed to delete comment ${id}`)
}
