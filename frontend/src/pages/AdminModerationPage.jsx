import React, { useEffect, useState } from 'react'
import { Check, X, Trash2, Eye, ShieldAlert, AlertTriangle } from 'lucide-react'
import api from '../services/api'

export default function AdminModerationPage() {
  const [tab, setTab] = useState('pending')
  const [questions, setQuestions] = useState([])
  const [reports, setReports] = useState([])
  const [inspectQ, setInspectQ] = useState(null)
  const [rejectModalQ, setRejectModalQ] = useState(null)
  const [rejectReason, setRejectReason] = useState('')
  const [feedback, setFeedback] = useState('')
  const [error, setError] = useState('')

  const loadData = async () => {
    setError('')
    try {
      if (tab === 'reports') {
        const { data } = await api.get('/admin/reports', { params: { status: 'open' } })
        setReports(data)
      } else {
        const { data } = await api.get('/admin/questions', { params: { status: tab } })
        setQuestions(data)
      }
    } catch (e) {
      setError(e.response?.data?.detail || 'Failed to load moderation queue.')
    }
  }

  useEffect(() => {
    loadData()
  }, [tab])

  const handleInspect = async (qId) => {
    const { data } = await api.get(`/questions/${qId}/manage`)
    setInspectQ(data)
  }

  const handleApprove = async (qId) => {
    setError('')
    setFeedback('')
    try {
      await api.post(`/admin/questions/${qId}/approve`)
      setFeedback(`Question #${qId} approved and published.`)
      setInspectQ(null)
      loadData()
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not approve question.')
    }
  }

  const handleRejectSubmit = async (e) => {
    e.preventDefault()
    if (!rejectModalQ) return
    try {
      await api.post(`/admin/questions/${rejectModalQ.id}/reject`, {
        reason: rejectReason,
      })
      setFeedback(`Question #${rejectModalQ.id} rejected.`)
      setRejectModalQ(null)
      setRejectReason('')
      setInspectQ(null)
      loadData()
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not reject question.')
    }
  }

  const handleRemove = async (qId) => {
    if (!window.confirm('Remove this question from the shared pool?')) return
    await api.delete(`/admin/questions/${qId}`)
    setFeedback(`Question #${qId} removed.`)
    setInspectQ(null)
    loadData()
  }

  const handleResolveReport = async (reportId, action) => {
    await api.post(`/admin/reports/${reportId}/resolve`, { action })
    setFeedback(`Report #${reportId} updated (${action}).`)
    loadData()
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
          <ShieldAlert className="w-6 h-6 text-rose-500" />
          Admin Moderation Console
        </h1>
        <p className="text-sm text-zinc-400 mt-1">
          Review submitted C problems, inspect all 6 test cases, approve/reject submissions, and resolve reports.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          { key: 'pending', label: 'Pending Review' },
          { key: 'published', label: 'Published' },
          { key: 'rejected', label: 'Rejected' },
          { key: 'all', label: 'All Questions' },
          { key: 'reports', label: 'Open Reports' },
        ].map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              tab === t.key
                ? 'bg-rose-600 text-white border-rose-500'
                : 'bg-[#111116] text-zinc-400 border-[#262633] hover:text-white'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300">
          {error}
        </div>
      )}
      {feedback && (
        <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-300">
          {feedback}
        </div>
      )}

      {tab === 'reports' ? (
        <div className="space-y-3">
          {reports.length === 0 ? (
            <div className="p-10 text-center rounded-2xl bg-[#111116] border border-[#242430] text-sm text-zinc-400">
              No open reports.
            </div>
          ) : (
            reports.map((r) => (
              <div
                key={r.id}
                className="p-5 rounded-2xl bg-[#111116] border border-[#242430] flex flex-col sm:flex-row sm:items-center justify-between gap-4"
              >
                <div>
                  <div className="text-xs text-rose-400 font-semibold flex items-center gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5" />
                    {r.reason}
                  </div>
                  <div className="text-sm font-semibold text-white mt-1">
                    Question #{r.question_id}: {r.question_title}
                  </div>
                  {r.details && <p className="text-xs text-zinc-400 mt-1">{r.details}</p>}
                  <div className="text-[11px] text-zinc-500 mt-1">
                    Reported by {r.reporter_username} • {new Date(r.created_at).toLocaleString()}
                  </div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    onClick={() => handleResolveReport(r.id, 'dismiss')}
                    className="px-3 py-1.5 rounded-lg bg-[#1a1a24] text-xs text-zinc-300 hover:text-white"
                  >
                    Dismiss
                  </button>
                  <button
                    onClick={() => handleResolveReport(r.id, 'remove_question')}
                    className="px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-xs font-semibold text-white"
                  >
                    Remove Question
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      ) : (
        <div className="bg-[#111116] border border-[#242430] rounded-2xl overflow-hidden">
          {questions.length === 0 ? (
            <div className="p-10 text-center text-sm text-zinc-400">
              No questions in &ldquo;{tab}&rdquo; queue.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-[#16161e] border-b border-[#242430] text-xs uppercase tracking-wider text-zinc-400">
                  <tr>
                    <th className="px-5 py-3.5">Question</th>
                    <th className="px-4 py-3.5">Author</th>
                    <th className="px-4 py-3.5">Difficulty / Topic</th>
                    <th className="px-4 py-3.5">Ref Validated</th>
                    <th className="px-4 py-3.5">Status</th>
                    <th className="px-5 py-3.5 text-right">Moderation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#1f1f2a]">
                  {questions.map((q) => (
                    <tr key={q.id} className="hover:bg-[#15151d]">
                      <td className="px-5 py-3.5 font-semibold text-white">
                        #{q.id} {q.title}
                      </td>
                      <td className="px-4 py-3.5 text-xs text-zinc-300">{q.author_username}</td>
                      <td className="px-4 py-3.5 text-xs text-zinc-400">
                        {q.difficulty} • {q.topic}
                      </td>
                      <td className="px-4 py-3.5 text-xs">
                        {q.is_validated_by_author ? (
                          <span className="text-emerald-400 font-semibold">Yes</span>
                        ) : (
                          <span className="text-amber-400">No</span>
                        )}
                      </td>
                      <td className="px-4 py-3.5 text-xs capitalize text-zinc-300">{q.status}</td>
                      <td className="px-5 py-3.5 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            onClick={() => handleInspect(q.id)}
                            className="p-1.5 rounded-lg bg-[#1a1a24] hover:bg-[#242432] text-zinc-300"
                            title="Inspect"
                          >
                            <Eye className="w-3.5 h-3.5" />
                          </button>
                          {q.status !== 'published' && (
                            <button
                              onClick={() => handleApprove(q.id)}
                              className="p-1.5 rounded-lg bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300"
                              title="Approve"
                            >
                              <Check className="w-3.5 h-3.5" />
                            </button>
                          )}
                          {q.status !== 'rejected' && (
                            <button
                              onClick={() => setRejectModalQ(q)}
                              className="p-1.5 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 text-amber-300"
                              title="Reject"
                            >
                              <X className="w-3.5 h-3.5" />
                            </button>
                          )}
                          <button
                            onClick={() => handleRemove(q.id)}
                            className="p-1.5 rounded-lg bg-rose-500/20 hover:bg-rose-500/30 text-rose-300"
                            title="Remove"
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
          )}
        </div>
      )}

      {/* Inspect Full Question + 6 Test Cases Modal */}
      {inspectQ && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-3xl max-h-[85vh] overflow-y-auto bg-[#111116] border border-[#262633] rounded-2xl p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-white">
                Inspect #{inspectQ.id}: {inspectQ.title}
              </h3>
              <button onClick={() => setInspectQ(null)} className="text-zinc-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <p className="text-sm text-zinc-300 whitespace-pre-wrap">{inspectQ.problem_statement}</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              {inspectQ.test_cases.map((tc) => (
                <div key={tc.case_number} className="p-3 rounded-xl bg-[#09090c] border border-[#242430]">
                  <div className="font-semibold text-rose-400 mb-1">
                    TC #{tc.case_number} ({tc.is_hidden ? 'Hidden • 1 Mark' : 'Visible • 0 Marks'})
                  </div>
                  <div className="text-zinc-500">Input:</div>
                  <pre className="font-mono text-zinc-200 whitespace-pre-wrap">{tc.input_data}</pre>
                  <div className="text-zinc-500 mt-1">Expected:</div>
                  <pre className="font-mono text-zinc-200 whitespace-pre-wrap">{tc.expected_output}</pre>
                </div>
              ))}
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => handleApprove(inspectQ.id)}
                className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white"
              >
                Approve &amp; Publish
              </button>
              <button
                onClick={() => setRejectModalQ(inspectQ)}
                className="px-4 py-2 rounded-xl bg-amber-600 hover:bg-amber-500 text-xs font-semibold text-white"
              >
                Reject
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Reject Reason Modal */}
      {rejectModalQ && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <form
            onSubmit={handleRejectSubmit}
            className="w-full max-w-md bg-[#111116] border border-[#262633] rounded-2xl p-6 space-y-4"
          >
            <h3 className="text-base font-bold text-white">
              Reject Question #{rejectModalQ.id}
            </h3>
            <textarea
              required
              minLength={5}
              rows={3}
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              placeholder="Provide clear moderation feedback..."
              className="w-full p-3 rounded-xl bg-[#09090c] border border-[#262633] text-sm text-white outline-none"
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setRejectModalQ(null)}
                className="px-3.5 py-2 rounded-xl bg-[#1a1a24] text-xs text-zinc-300"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-xs font-semibold text-white"
              >
                Confirm Rejection
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
