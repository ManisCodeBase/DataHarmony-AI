export interface Project {
  id: string
  key: string
  name: string
  description?: string
  lead?: string
  project_type: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface Sprint {
  id: string
  project_id: string
  name: string
  goal?: string
  status: string
  start_date?: string
  end_date?: string
  created_at: string
}

export interface Issue {
  id: string
  issue_key: string
  project_id: string
  sprint_id?: string
  title: string
  description?: string
  issue_type: string
  status: string
  priority: string
  assignee?: string
  reporter?: string
  story_points?: number
  due_date?: string
  resolved_at?: string
  created_at: string
  updated_at: string
}

export interface Comment {
  id: string
  issue_id: string
  author: string
  body: string
  created_at: string
  updated_at: string
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  pages: number
}
