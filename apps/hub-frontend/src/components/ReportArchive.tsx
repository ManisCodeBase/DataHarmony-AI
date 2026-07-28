import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { FileDown, ChevronLeft, ChevronRight, FileText } from 'lucide-react';
import { fetchReports, getReportDownloadUrl } from '../api/reports';

export function ReportArchive() {
  const [page, setPage] = useState(1);
  const limit = 5;

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['reports', page],
    queryFn: () => fetchReports(page, limit),
    refetchInterval: 10_000,
  });

  const totalPages = data ? Math.ceil(data.total / limit) : 1;

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-sm font-semibold text-gray-800">Report Archive</h2>
        <button
          onClick={() => refetch()}
          className="text-xs text-blue-600 hover:underline"
        >
          Refresh
        </button>
      </div>

      {isLoading && (
        <p className="text-xs text-gray-400 text-center py-4">Loading…</p>
      )}
      {isError && (
        <p className="text-xs text-red-500 text-center py-4">Failed to load reports</p>
      )}

      {data && data.reports.length === 0 && (
        <p className="text-xs text-gray-400 text-center py-4">No reports yet</p>
      )}

      {data && data.reports.length > 0 && (
        <div className="space-y-2">
          {data.reports.map((report) => (
            <div
              key={report.id}
              className="flex items-center gap-2 p-2 rounded-lg bg-gray-50 hover:bg-gray-100 transition-colors"
            >
              <FileText className="w-4 h-4 text-gray-400 flex-shrink-0" />
              <div className="flex-1 min-w-0">
                <p className="text-xs font-medium text-gray-800 truncate">{report.filename}</p>
                <p className="text-xs text-gray-500">
                  {report.intent.replace('_', ' ')} ·{' '}
                  {new Date(report.created_at).toLocaleDateString()} ·{' '}
                  {Math.round(report.file_size_bytes / 1024)}KB
                </p>
              </div>
              <a
                href={getReportDownloadUrl(report.id)}
                target="_blank"
                rel="noreferrer"
                className="flex-shrink-0 p-1.5 text-blue-600 hover:bg-blue-50 rounded transition-colors"
                title="Download PDF"
              >
                <FileDown className="w-3.5 h-3.5" />
              </a>
            </div>
          ))}
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex items-center justify-between mt-3">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="p-1 text-gray-400 hover:text-gray-600 disabled:opacity-30"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <span className="text-xs text-gray-500">
            {page} / {totalPages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            className="p-1 text-gray-400 hover:text-gray-600 disabled:opacity-30"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      )}
    </div>
  );
}
