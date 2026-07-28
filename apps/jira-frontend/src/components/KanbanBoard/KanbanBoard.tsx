import { Pencil, Trash2 } from 'lucide-react'
import type { Issue } from '../../types'

const COLUMNS: { key: string; label: string; color: string }[] = [
  { key: 'todo', label: 'To Do', color: 'bg-gray-100 text-gray-700' },
  { key: 'in_progress', label: 'In Progress', color: 'bg-blue-100 text-blue-700' },
  { key: 'in_review', label: 'In Review', color: 'bg-yellow-100 text-yellow-700' },
  { key: 'done', label: 'Done', color: 'bg-green-100 text-green-700' },
]

const PRIORITY_BADGE: Record<string, string> = {
  critical: 'bg-red-100 text-red-700',
  high: 'bg-orange-100 text-orange-700',
  medium: 'bg-blue-100 text-blue-700',
  low: 'bg-gray-100 text-gray-600',
}

function getInitials(name?: string): string {
  if (!name) return '?'
  return name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .toUpperCase()
    .slice(0, 2)
}

interface IssueCardProps {
  issue: Issue
  onEdit?: (issue: Issue) => void
  onDelete?: (issue: Issue) => void
}

function IssueCard({ issue, onEdit, onDelete }: IssueCardProps) {
  const borderColor =
    {
      critical: 'border-l-red-500',
      high: 'border-l-orange-500',
      medium: 'border-l-blue-500',
      low: 'border-l-gray-400',
    }[issue.priority] ?? 'border-l-gray-300'

  return (
    <div
      className={`relative group bg-white rounded-lg shadow-sm border border-gray-100 border-l-4 ${borderColor} p-3 space-y-2 hover:shadow-md transition-shadow`}
    >
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-mono text-gray-400 whitespace-nowrap">{issue.issue_key}</span>
        {issue.story_points != null && (
          <span className="text-xs bg-gray-100 text-gray-600 rounded px-1.5 py-0.5 font-medium">
            {issue.story_points}sp
          </span>
        )}
      </div>
      <p className="text-sm text-gray-800 font-medium leading-snug line-clamp-2">{issue.title}</p>
      <div className="flex items-center justify-between gap-2">
        <span
          className={`text-xs px-2 py-0.5 rounded-full font-medium ${PRIORITY_BADGE[issue.priority] ?? 'bg-gray-100 text-gray-600'}`}
        >
          {issue.priority}
        </span>
        {issue.assignee && (
          <div
            className="w-6 h-6 rounded-full text-white text-xs font-bold flex items-center justify-center flex-shrink-0"
            style={{ backgroundColor: '#0052CC' }}
            title={issue.assignee}
          >
            {getInitials(issue.assignee)}
          </div>
        )}
      </div>

      {(onEdit || onDelete) && (
        <div className="absolute top-2 right-2 hidden group-hover:flex gap-1">
          {onEdit && (
            <button
              onClick={(e) => {
                e.stopPropagation()
                onEdit(issue)
              }}
              className="p-1 bg-white rounded shadow-sm text-gray-400 hover:text-blue-600 border border-gray-100"
              title="Edit"
            >
              <Pencil size={11} />
            </button>
          )}
          {onDelete && (
            <button
              onClick={(e) => {
                e.stopPropagation()
                onDelete(issue)
              }}
              className="p-1 bg-white rounded shadow-sm text-gray-400 hover:text-red-600 border border-gray-100"
              title="Delete"
            >
              <Trash2 size={11} />
            </button>
          )}
        </div>
      )}
    </div>
  )
}

interface KanbanBoardProps {
  issues: Issue[]
  onEditIssue?: (issue: Issue) => void
  onDeleteIssue?: (issue: Issue) => void
}

export function KanbanBoard({ issues, onEditIssue, onDeleteIssue }: KanbanBoardProps) {
  const byStatus = (status: string) => issues.filter((i) => i.status === status)

  return (
    <div className="grid grid-cols-4 gap-4 min-h-96">
      {COLUMNS.map((col) => {
        const colIssues = byStatus(col.key)
        return (
          <div key={col.key} className="flex flex-col gap-3">
            <div className={`flex items-center justify-between px-3 py-2 rounded-lg ${col.color}`}>
              <span className="text-sm font-semibold">{col.label}</span>
              <span className="text-xs font-bold bg-white/60 rounded-full px-2 py-0.5">
                {colIssues.length}
              </span>
            </div>
            <div className="flex flex-col gap-2">
              {colIssues.map((issue) => (
                <IssueCard
                  key={issue.id}
                  issue={issue}
                  onEdit={onEditIssue}
                  onDelete={onDeleteIssue}
                />
              ))}
              {colIssues.length === 0 && (
                <div className="text-xs text-gray-300 italic text-center py-4">No issues</div>
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
}
