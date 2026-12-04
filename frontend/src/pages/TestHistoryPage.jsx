import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, History as HistoryIcon } from 'lucide-react'
import api from '../services/api'

function formatDuration(sec) {
  const m = Math.floor(sec / 60)
  const s = sec % 60
  return `${m}m ${s}s`
}

export default function TestHistoryPage() {
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .get('/tests/history')
      .then((res) => setHistory(res.data))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Test History</h1>
          <p className="text-sm text-zinc-400 mt-1">
            Review all your completed and timed-out C-Arena assessments.
          </p>
        </div>
        <Link
          to="/test"
          className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-xs font-semibold text-white shadow-crimson"
        >
          New Test
        </Link>
      </div>

      {loading ? (
        <div className="py-12 text-center text-sm text-zinc-500">Loading test history...</div>
      ) : history.length === 0 ? (
        <div className="p-12 text-center rounded-2xl bg-[#111116] border border-[#242430] space-y-2">
          <HistoryIcon className="w-8 h-8 text-zinc-600 mx-auto" />
          <div className="text-sm text-zinc-400">You haven&apos;t completed any tests yet.</div>
        </div>
      ) : (
        <div className="bg-[#111116] border border-[#242430] rounded-2xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#16161e] border-b border-[#242430] text-xs uppercase tracking-wider text-zinc-400">
                <tr>
                  <th className="px-5 py-3.5">Test Date</th>
                  <th className="px-4 py-3.5">Score</th>
                  <th className="px-4 py-3.5">Percentage</th>
                  <th className="px-4 py-3.5">Duration</th>
                  <th className="px-4 py-3.5">Status</th>
                  <th className="px-5 py-3.5 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1f1f2a]">
                {history.map((item) => (
                  <tr key={item.id} className="hover:bg-[#15151d] transition-colors">
                    <td className="px-5 py-3.5 text-xs text-zinc-200">
                      {new Date(item.started_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3.5 font-mono text-xs font-semibold text-white">
                      {item.total_score} / {item.max_score}
                    </td>
                    <td className="px-4 py-3.5 font-mono text-xs text-rose-400 font-semibold">
                      {item.percentage}%
                    </td>
                    <td className="px-4 py-3.5 font-mono text-xs text-zinc-300">
                      {formatDuration(item.time_taken_seconds)}
                    </td>
                    <td className="px-4 py-3.5">
                      <span
                        className={`px-2.5 py-0.5 text-xs font-semibold rounded-md border capitalize ${
                          item.status === 'completed'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : 'bg-amber-500/15 text-amber-300 border-amber-500/30'
                        }`}
                      >
                        {item.status.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <Link
                        to={`/tests/${item.id}/results`}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-rose-400 hover:text-rose-300"
                      >
                        Open Results
                        <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
