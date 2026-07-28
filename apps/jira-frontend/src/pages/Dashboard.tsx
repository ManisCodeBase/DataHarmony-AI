import { useState } from 'react'
import { LayoutGrid, Bug, Folder, Timer, MessageSquare, Activity, Plus, Pencil, Trash2 } from 'lucide-react'
import { format, parseISO } from 'date-fns'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { ColumnDef } from '@tanstack/react-table'
import { usePollingData } from '../hooks/usePolling'
import {
  getIssues, getProjects, getSprints, getComments,
  createIssue, updateIssue, deleteIssue,
  createProject, updateProject, deleteProject,
  createSprint, updateSprint, deleteSprint,
  createComment, updateComment, deleteComment,
} from '../api/jiraApi'
import { LiveIndicator } from '../components/LiveIndicator'
import { StatCard } from '../components/StatCard'
import { LiveGrid } from '../components/DataGrid/LiveGrid'
import { KanbanBoard } from '../components/KanbanBoard/KanbanBoard'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { IssueModal } from '../components/Modals/IssueModal'
import { ProjectModal } from '../components/Modals/ProjectModal'
import { SprintModal } from '../components/Modals/SprintModal'
import { CommentModal } from '../components/Modals/CommentModal'
import type { Issue, Project, Sprint, Comment } from '../types'

const TABS = [
  { id: 'board', label: 'Board', icon: <LayoutGrid size={15} /> },
  { id: 'issues', label: 'Issues', icon: <Bug size={15} /> },
  { id: 'projects', label: 'Projects', icon: <Folder size={15} /> },
  { id: 'sprints', label: 'Sprints', icon: <Timer size={15} /> },
  { id: 'comments', label: 'Comments', icon: <MessageSquare size={15} /> },
]

const STATUS_BADGE: Record<string, string> = {
  todo: 'bg-gray-100 text-gray-600',
  in_progress: 'bg-blue-100 text-blue-700',
  in_review: 'bg-yellow-100 text-yellow-700',
  done: 'bg-green-100 text-green-700',
  cancelled: 'bg-red-100 text-red-700',
  active: 'bg-green-100 text-green-700',
  planning: 'bg-gray-100 text-gray-600',
  completed: 'bg-blue-100 text-blue-700',
}

const ISSUE_TYPE_BADGE: Record<string, string> = {
  bug: 'bg-red-100 text-red-700',
  story: 'bg-green-100 text-green-700',
  task: 'bg-blue-100 text-blue-700',
  epic: 'bg-purple-100 text-purple-700',
  subtask: 'bg-gray-100 text-gray-600',
}

const PRIORITY_BADGE: Record<string, string> = {
  critical: 'bg-red-100 text-red-700',
  high: 'bg-orange-100 text-orange-700',
  medium: 'bg-blue-100 text-blue-700',
  low: 'bg-gray-100 text-gray-600',
}

function Badge({ text, styleMap }: { text: string; styleMap: Record<string, string> }) {
  const cls = styleMap[text] ?? 'bg-gray-100 text-gray-600'
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${cls}`}>
      {text.replace('_', ' ')}
    </span>
  )
}

function fmt(dateStr?: string) {
  if (!dateStr) return '—'
  try {
    return format(parseISO(dateStr), 'MMM d, yyyy')
  } catch {
    return dateStr
  }
}

const issueColumns: ColumnDef<Issue, unknown>[] = [
  {
    accessorKey: 'issue_key',
    header: 'Key',
    cell: (info) => (
      <span className="font-mono text-xs font-semibold" style={{ color: '#0052CC' }}>
        {info.getValue() as string}
      </span>
    ),
  },
  {
    accessorKey: 'title',
    header: 'Title',
    cell: (info) => (
      <span className="max-w-xs truncate block" title={info.getValue() as string}>
        {info.getValue() as string}
      </span>
    ),
  },
  {
    accessorKey: 'issue_type',
    header: 'Type',
    cell: (info) => <Badge text={info.getValue() as string} styleMap={ISSUE_TYPE_BADGE} />,
  },
  {
    accessorKey: 'status',
    header: 'Status',
    cell: (info) => <Badge text={info.getValue() as string} styleMap={STATUS_BADGE} />,
  },
  {
    accessorKey: 'priority',
    header: 'Priority',
    cell: (info) => <Badge text={info.getValue() as string} styleMap={PRIORITY_BADGE} />,
  },
  {
    accessorKey: 'assignee',
    header: 'Assignee',
    cell: (info) => <span className="text-gray-600">{(info.getValue() as string) ?? '—'}</span>,
  },
]

const sprintColumns: ColumnDef<Sprint, unknown>[] = [
  { accessorKey: 'name', header: 'Sprint Name' },
  { accessorKey: 'project_id', header: 'Project' },
  {
    accessorKey: 'status',
    header: 'Status',
    cell: (info) => <Badge text={info.getValue() as string} styleMap={STATUS_BADGE} />,
  },
  {
    accessorKey: 'start_date',
    header: 'Start',
    cell: (info) => fmt(info.getValue() as string | undefined),
  },
  {
    accessorKey: 'end_date',
    header: 'End',
    cell: (info) => fmt(info.getValue() as string | undefined),
  },
  {
    accessorKey: 'goal',
    header: 'Goal',
    cell: (info) => (
      <span className="text-gray-500 text-xs max-w-xs truncate block" title={info.getValue() as string}>
        {(info.getValue() as string) ?? '—'}
      </span>
    ),
  },
]

const commentColumns: ColumnDef<Comment, unknown>[] = [
  { accessorKey: 'issue_id', header: 'Issue ID' },
  { accessorKey: 'author', header: 'Author' },
  {
    accessorKey: 'body',
    header: 'Comment',
    cell: (info) => (
      <span className="max-w-xs truncate block text-gray-600" title={info.getValue() as string}>
        {info.getValue() as string}
      </span>
    ),
  },
  {
    accessorKey: 'created_at',
    header: 'Date',
    cell: (info) => fmt(info.getValue() as string),
  },
]

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState('board')
  const [lastUpdated, setLastUpdated] = useState<Date>(new Date())
  const queryClient = useQueryClient()

  // ── Modal state ───────────────────────────────────────────────────────────
  const [issueModal, setIssueModal] = useState<{ open: boolean; record: Issue | null }>({ open: false, record: null })
  const [projectModal, setProjectModal] = useState<{ open: boolean; record: Project | null }>({ open: false, record: null })
  const [sprintModal, setSprintModal] = useState<{ open: boolean; record: Sprint | null }>({ open: false, record: null })
  const [commentModal, setCommentModal] = useState<{ open: boolean; record: Comment | null }>({ open: false, record: null })
  const [deleteTarget, setDeleteTarget] = useState<{ type: string; id: string; name: string } | null>(null)

  // ── Queries ───────────────────────────────────────────────────────────────
  const issuesQuery = usePollingData(
    ['issues'],
    async () => {
      const data = await getIssues({ size: 100 })
      setLastUpdated(new Date())
      return data
    },
    3000,
  )
  const projectsQuery = usePollingData(['projects'], () => getProjects(1, 50), 3000)
  const sprintsQuery = usePollingData(['sprints'], () => getSprints({ size: 50 }), 3000)
  const commentsQuery = usePollingData(['comments'], () => getComments({ size: 50 }), 3000)

  const issues = issuesQuery.data?.items ?? []
  const projects = projectsQuery.data?.items ?? []
  const sprints = sprintsQuery.data?.items ?? []
  const comments = commentsQuery.data?.items ?? []

  const openIssues = issues.filter((i) => i.status !== 'done' && i.status !== 'cancelled').length
  const inProgress = issues.filter((i) => i.status === 'in_progress').length

  // ── Issue mutations ───────────────────────────────────────────────────────
  const createIssueMut = useMutation({
    mutationFn: (data: Partial<Issue> & { project_id: string; title: string }) => createIssue(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['issues'] })
      setIssueModal({ open: false, record: null })
    },
  })
  const updateIssueMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Issue> }) => updateIssue(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['issues'] })
      setIssueModal({ open: false, record: null })
    },
  })
  const deleteIssueMut = useMutation({
    mutationFn: deleteIssue,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['issues'] })
      setDeleteTarget(null)
    },
  })

  // ── Project mutations ─────────────────────────────────────────────────────
  const createProjectMut = useMutation({
    mutationFn: (data: Partial<Project>) => createProject(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      setProjectModal({ open: false, record: null })
    },
  })
  const updateProjectMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Project> }) => updateProject(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      setProjectModal({ open: false, record: null })
    },
  })
  const deleteProjectMut = useMutation({
    mutationFn: deleteProject,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      setDeleteTarget(null)
    },
  })

  // ── Sprint mutations ──────────────────────────────────────────────────────
  const createSprintMut = useMutation({
    mutationFn: (data: Partial<Sprint> & { project_id: string; name: string }) => createSprint(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sprints'] })
      setSprintModal({ open: false, record: null })
    },
  })
  const updateSprintMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Sprint> }) => updateSprint(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sprints'] })
      setSprintModal({ open: false, record: null })
    },
  })
  const deleteSprintMut = useMutation({
    mutationFn: deleteSprint,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sprints'] })
      setDeleteTarget(null)
    },
  })

  // ── Comment mutations ─────────────────────────────────────────────────────
  const createCommentMut = useMutation({
    mutationFn: (data: { issue_id: string; author: string; body: string }) => createComment(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['comments'] })
      setCommentModal({ open: false, record: null })
    },
  })
  const updateCommentMut = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Comment> }) => updateComment(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['comments'] })
      setCommentModal({ open: false, record: null })
    },
  })
  const deleteCommentMut = useMutation({
    mutationFn: deleteComment,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['comments'] })
      setDeleteTarget(null)
    },
  })

  // ── Submit handlers ───────────────────────────────────────────────────────
  const handleIssueSubmit = (data: Partial<Issue>) => {
    if (issueModal.record) {
      updateIssueMut.mutate({ id: issueModal.record.id, data })
    } else {
      createIssueMut.mutate(data as Partial<Issue> & { project_id: string; title: string })
    }
  }

  const handleProjectSubmit = (data: Partial<Project>) => {
    if (projectModal.record) {
      updateProjectMut.mutate({ id: projectModal.record.id, data })
    } else {
      createProjectMut.mutate(data)
    }
  }

  const handleSprintSubmit = (data: Partial<Sprint>) => {
    if (sprintModal.record) {
      updateSprintMut.mutate({ id: sprintModal.record.id, data })
    } else {
      createSprintMut.mutate(data as Partial<Sprint> & { project_id: string; name: string })
    }
  }

  const handleCommentSubmit = (data: Partial<Comment>) => {
    if (commentModal.record) {
      updateCommentMut.mutate({ id: commentModal.record.id, data })
    } else {
      createCommentMut.mutate(data as { issue_id: string; author: string; body: string })
    }
  }

  const handleDeleteConfirm = () => {
    if (!deleteTarget) return
    const { type, id } = deleteTarget
    if (type === 'issue') deleteIssueMut.mutate(id)
    else if (type === 'project') deleteProjectMut.mutate(id)
    else if (type === 'sprint') deleteSprintMut.mutate(id)
    else if (type === 'comment') deleteCommentMut.mutate(id)
  }

  const isDeletePending =
    deleteIssueMut.isPending ||
    deleteProjectMut.isPending ||
    deleteSprintMut.isPending ||
    deleteCommentMut.isPending

  const isIssuePending = createIssueMut.isPending || updateIssueMut.isPending
  const isProjectPending = createProjectMut.isPending || updateProjectMut.isPending
  const isSprintPending = createSprintMut.isPending || updateSprintMut.isPending
  const isCommentPending = createCommentMut.isPending || updateCommentMut.isPending

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="text-white shadow-lg" style={{ backgroundColor: '#0052CC' }}>
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 bg-white/20 rounded flex items-center justify-center">
              <LayoutGrid size={18} className="text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight">Jira Ticketing Simulation</h1>
              <p className="text-blue-200 text-xs">MCP Demo · Jira-style project management</p>
            </div>
          </div>
          <LiveIndicator isLive={!issuesQuery.isError} lastUpdated={lastUpdated} />
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-6 space-y-6">
        {/* Stat Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard
            title="Total Issues"
            value={issuesQuery.data?.total ?? 0}
            icon={<Bug size={20} />}
            color="bg-blue-500"
          />
          <StatCard
            title="Open Issues"
            value={openIssues}
            icon={<Activity size={20} />}
            color="bg-orange-500"
          />
          <StatCard
            title="In Progress"
            value={inProgress}
            icon={<Timer size={20} />}
            color="bg-purple-500"
          />
          <StatCard
            title="Projects"
            value={projectsQuery.data?.total ?? 0}
            icon={<Folder size={20} />}
            color="bg-green-500"
          />
        </div>

        {/* Tabs */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="flex border-b border-gray-100 overflow-x-auto">
            {TABS.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 px-5 py-3 text-sm font-medium whitespace-nowrap transition-colors border-b-2 ${
                  activeTab === tab.id
                    ? 'border-b-2 text-white'
                    : 'border-transparent text-gray-500 hover:text-gray-800 hover:bg-gray-50'
                }`}
                style={
                  activeTab === tab.id
                    ? { borderBottomColor: '#0052CC', color: '#0052CC', borderBottomWidth: 2 }
                    : {}
                }
              >
                {tab.icon}
                {tab.label}
              </button>
            ))}
          </div>

          <div className="p-5">
            {/* Board Tab */}
            {activeTab === 'board' && (
              <div>
                <div className="flex justify-end mb-3">
                  <button
                    onClick={() => setIssueModal({ open: true, record: null })}
                    className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white rounded-lg"
                    style={{ backgroundColor: '#0052CC' }}
                  >
                    <Plus size={14} /> New Issue
                  </button>
                </div>
                <KanbanBoard
                  issues={issues}
                  onEditIssue={(issue) => setIssueModal({ open: true, record: issue })}
                  onDeleteIssue={(issue) =>
                    setDeleteTarget({ type: 'issue', id: issue.id, name: issue.issue_key })
                  }
                />
              </div>
            )}

            {/* Issues Tab */}
            {activeTab === 'issues' && (
              <div>
                <div className="flex justify-end mb-3">
                  <button
                    onClick={() => setIssueModal({ open: true, record: null })}
                    className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white rounded-lg"
                    style={{ backgroundColor: '#0052CC' }}
                  >
                    <Plus size={14} /> New Issue
                  </button>
                </div>
                <LiveGrid
                  data={issues}
                  columns={issueColumns}
                  isLoading={issuesQuery.isLoading}
                  onEdit={(row) => setIssueModal({ open: true, record: row })}
                  onDelete={(row) =>
                    setDeleteTarget({ type: 'issue', id: row.id, name: row.issue_key })
                  }
                />
              </div>
            )}

            {/* Projects Tab */}
            {activeTab === 'projects' && (
              <div>
                <div className="flex justify-end mb-3">
                  <button
                    onClick={() => setProjectModal({ open: true, record: null })}
                    className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white rounded-lg"
                    style={{ backgroundColor: '#0052CC' }}
                  >
                    <Plus size={14} /> New Project
                  </button>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {projectsQuery.isLoading
                    ? Array.from({ length: 3 }).map((_, i) => (
                        <div key={i} className="bg-gray-100 animate-pulse rounded-xl h-32" />
                      ))
                    : projects.map((proj) => (
                        <div
                          key={proj.id}
                          className="bg-white border border-gray-100 rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow"
                        >
                          <div className="flex items-start gap-3">
                            <div
                              className="w-10 h-10 rounded-lg flex items-center justify-center text-white font-bold text-sm flex-shrink-0"
                              style={{ backgroundColor: '#0052CC' }}
                            >
                              {proj.key}
                            </div>
                            <div className="min-w-0 flex-1">
                              <h3 className="font-semibold text-gray-900 truncate">{proj.name}</h3>
                              <p className="text-xs text-gray-400 mt-0.5">{proj.lead ?? 'No lead'}</p>
                              <div className="flex items-center gap-2 mt-2">
                                <span className="text-xs bg-blue-50 text-blue-600 px-2 py-0.5 rounded font-medium">
                                  {proj.project_type}
                                </span>
                                <span
                                  className={`text-xs px-2 py-0.5 rounded font-medium ${
                                    proj.is_active ? 'bg-green-50 text-green-600' : 'bg-gray-50 text-gray-500'
                                  }`}
                                >
                                  {proj.is_active ? 'Active' : 'Inactive'}
                                </span>
                              </div>
                            </div>
                          </div>
                          {proj.description && (
                            <p className="text-xs text-gray-500 mt-3 line-clamp-2">{proj.description}</p>
                          )}
                          <div className="flex items-center justify-between mt-2">
                            <p className="text-xs text-gray-300">
                              {issues.filter((i) => i.project_id === proj.id).length} issues
                            </p>
                            <div className="flex gap-1">
                              <button
                                onClick={() => setProjectModal({ open: true, record: proj })}
                                className="p-1 text-gray-400 hover:text-blue-600 rounded"
                                title="Edit"
                              >
                                <Pencil size={13} />
                              </button>
                              <button
                                onClick={() =>
                                  setDeleteTarget({ type: 'project', id: proj.id, name: proj.name })
                                }
                                className="p-1 text-gray-400 hover:text-red-600 rounded"
                                title="Delete"
                              >
                                <Trash2 size={13} />
                              </button>
                            </div>
                          </div>
                        </div>
                      ))}
                  {!projectsQuery.isLoading && projects.length === 0 && (
                    <p className="col-span-3 text-center text-gray-400 italic py-8">No projects found</p>
                  )}
                </div>
              </div>
            )}

            {/* Sprints Tab */}
            {activeTab === 'sprints' && (
              <div>
                <div className="flex justify-end mb-3">
                  <button
                    onClick={() => setSprintModal({ open: true, record: null })}
                    className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white rounded-lg"
                    style={{ backgroundColor: '#0052CC' }}
                  >
                    <Plus size={14} /> New Sprint
                  </button>
                </div>
                <LiveGrid
                  data={sprints}
                  columns={sprintColumns}
                  isLoading={sprintsQuery.isLoading}
                  onEdit={(row) => setSprintModal({ open: true, record: row })}
                  onDelete={(row) =>
                    setDeleteTarget({ type: 'sprint', id: row.id, name: row.name })
                  }
                />
              </div>
            )}

            {/* Comments Tab */}
            {activeTab === 'comments' && (
              <div>
                <div className="flex justify-end mb-3">
                  <button
                    onClick={() => setCommentModal({ open: true, record: null })}
                    className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white rounded-lg"
                    style={{ backgroundColor: '#0052CC' }}
                  >
                    <Plus size={14} /> New Comment
                  </button>
                </div>
                <LiveGrid
                  data={comments}
                  columns={commentColumns}
                  isLoading={commentsQuery.isLoading}
                  onEdit={(row) => setCommentModal({ open: true, record: row })}
                  onDelete={(row) =>
                    setDeleteTarget({ type: 'comment', id: row.id, name: `comment by ${row.author}` })
                  }
                />
              </div>
            )}
          </div>
        </div>
      </main>

      {/* ── Modals ────────────────────────────────────────────────────────────── */}
      <IssueModal
        isOpen={issueModal.open}
        onClose={() => setIssueModal({ open: false, record: null })}
        onSubmit={handleIssueSubmit}
        isPending={isIssuePending}
        initial={issueModal.record}
      />

      <ProjectModal
        isOpen={projectModal.open}
        onClose={() => setProjectModal({ open: false, record: null })}
        onSubmit={handleProjectSubmit}
        isPending={isProjectPending}
        initial={projectModal.record}
      />

      <SprintModal
        isOpen={sprintModal.open}
        onClose={() => setSprintModal({ open: false, record: null })}
        onSubmit={handleSprintSubmit}
        isPending={isSprintPending}
        initial={sprintModal.record}
      />

      <CommentModal
        isOpen={commentModal.open}
        onClose={() => setCommentModal({ open: false, record: null })}
        onSubmit={handleCommentSubmit}
        isPending={isCommentPending}
        initial={commentModal.record}
      />

      <ConfirmDialog
        isOpen={deleteTarget !== null}
        title={`Delete ${deleteTarget?.type ?? ''}`}
        message={`Are you sure you want to delete "${deleteTarget?.name ?? ''}"? This action cannot be undone.`}
        onConfirm={handleDeleteConfirm}
        onCancel={() => setDeleteTarget(null)}
        isPending={isDeletePending}
      />
    </div>
  )
}
