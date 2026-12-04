import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Edit3, Trash2, Plus, Send, AlertCircle } from 'lucide-react'
import api from '../services/api'

const STATUS_BADGE = {
  draft: 'bg-zinc-700/40 text-zinc-300 border-zinc-600/40',
  pending: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  published: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  rejected: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
}

export default function MyContributionsPage() {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = () => {
    setLoading(true)
    api
      .get('/questions/mine')
      .then((res) => setItems(res.data))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    load()
  }, [])

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this question? Historical test results (if any) are preserved.')) return
    setError('')
    try {
      await api.delete(`/questions/${id}`)
      load()
    } catch (e) {
      setError(e.response?.data?.detail || 'Delete failed.')
    }
  }

  const handlePublish = async (id) => {
    setError('')
    try {
      await api.post(`/questions/${id}/publish`)
      load()
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not publish question.')
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">My Contributions</h1>
          <p className="text-sm text-zinc-400 mt-1">
            Manage your authored questions, track moderation status, and view attempt metrics.
          </p>
        </div>
        <Link
          to="/contribute"
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-xs font-semibold text-white shadow-crimson"
        >
          <Plus className="w-4 h-4" />
          New Question
        </Link>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300 flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="py-12 text-center text-sm text-zinc-500">Loading contributions...</div>
      ) : items.length === 0 ? (
        <div className="p-12 text-center rounded-2xl bg-[#111116] border border-[#242430] text-sm text-zinc-400">
          You haven&apos;t contributed any questions yet.
        </div>
      ) : (
        <div className="bg-[#111116] border border-[#242430] rounded-2xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#16161e] border-b border-[#242430] text-xs uppercase tracking-wider text-zinc-400">
                <tr>
                  <th className="px-5 py-3.5">Title</th>
                  <th className="px-4 py-3.5">Difficulty</th>
                  <th className="px-4 py-3.5">Topic</th>
                  <th className="px-4 py-3.5">Status</th>
                  <th className="px-4 py-3.5">Attempts</th>
                  <th className="px-4 py-3.5">Avg Score</th>
                  <th className="px-4 py-3.5">Uploaded</th>
                  <th className="px-5 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1f1f2a]">
                {items.map((q) => (
                  <tr key={q.id} className="hover:bg-[#15151d] transition-colors">
                    <td className="px-5 py-3.5">
                      <div className="font-semibold text-white">{q.title}</div>
                      <div className="text-[11px] text-zinc-500">v{q.current_version}</div>
                      {q.rejection_reason && (
                        <div className="text-xs text-rose-400 mt-1">
                          Rejected: {q.rejection_reason}
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3.5 text-xs text-zinc-300">{q.difficulty}</td>
                    <td className="px-4 py-3.5 text-xs text-zinc-300">{q.topic}</td>
                    <td className="px-4 py-3.5">
                      <span
                        className={`px-2.5 py-0.5 text-xs font-semibold rounded-md border capitalize ${
                          STATUS_BADGE[q.status] || ''
                        }`}
                      >
                        {q.status}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 text-xs font-mono text-zinc-300">{q.attempts}</td>
                    <td className="px-4 py-3.5 text-xs font-mono text-zinc-300">
                      {q.average_score} / 5
                    </td>
                    <td className="px-4 py-3.5 text-xs text-zinc-400">
                      {new Date(q.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <div className="inline-flex items-center gap-2">
                        {q.status === 'draft' && q.is_validated_by_author && (
                          <button
                            onClick={() => handlePublish(q.id)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-rose-600/20 hover:bg-rose-600/30 border border-rose-500/30 text-xs text-rose-300"
                          >
                            <Send className="w-3 h-3" />
                            Publish
                          </button>
                        )}
                        <Link
                          to={`/contribute/${q.id}`}
                          className="p-1.5 rounded-lg bg-[#1a1a24] hover:bg-[#242432] text-zinc-300"
                          title="Edit"
                        >
                          <Edit3 className="w-3.5 h-3.5" />
                        </Link>
                        <button
                          onClick={() => handleDelete(q.id)}
                          className="p-1.5 rounded-lg bg-[#1a1a24] hover:bg-rose-950/60 text-zinc-400 hover:text-rose-400"
                          title="Delete"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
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
