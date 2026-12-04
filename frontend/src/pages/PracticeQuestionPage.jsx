import React, { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, Flag, History, BookOpen, Eye, X } from 'lucide-react'
import api from '../services/api'
import CodeEditorPane, { DEFAULT_C_BOILERPLATE } from '../components/CodeEditorPane'
import OutputConsole from '../components/OutputConsole'

export default function PracticeQuestionPage() {
  const { id } = useParams()
  const [question, setQuestion] = useState(null)
  const [submissions, setSubmissions] = useState([])
  const [activeTab, setActiveTab] = useState('problem')
  const [code, setCode] = useState(DEFAULT_C_BOILERPLATE)
  const [evalResult, setEvalResult] = useState(null)
  const [evalError, setEvalError] = useState('')
  const [running, setRunning] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [reportOpen, setReportOpen] = useState(false)
  const [reportReason, setReportReason] = useState('Incorrect test case')
  const [reportDetails, setReportDetails] = useState('')
  const [reportMsg, setReportMsg] = useState('')

  const loadData = async () => {
    const [qRes, sRes] = await Promise.all([
      api.get(`/questions/${id}`),
      api.get(`/submissions/question/${id}`),
    ])
    setQuestion(qRes.data)
    setSubmissions(sRes.data)
  }

  useEffect(() => {
    loadData().catch(() => {})
  }, [id])

  const handleRun = async () => {
    setRunning(true)
    setEvalError('')
    try {
      const { data } = await api.post('/submissions/run', {
        question_id: Number(id),
        source_code: code,
      })
      setEvalResult(data)
    } catch (err) {
      setEvalError(err.response?.data?.detail || 'Failed to run code.')
    } finally {
      setRunning(false)
    }
  }

  const handleSubmit = async () => {
    setSubmitting(true)
    setEvalError('')
    try {
      const { data } = await api.post('/submissions/submit', {
        question_id: Number(id),
        source_code: code,
      })
      setEvalResult(data)
      const sRes = await api.get(`/submissions/question/${id}`)
      setSubmissions(sRes.data)
    } catch (err) {
      setEvalError(err.response?.data?.detail || 'Submission failed.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleReportSubmit = async (e) => {
    e.preventDefault()
    try {
      await api.post(`/questions/${id}/report`, {
        reason: reportReason,
        details: reportDetails,
      })
      setReportMsg('Report submitted to moderation team.')
      setTimeout(() => {
        setReportOpen(false)
        setReportMsg('')
        setReportDetails('')
      }, 1200)
    } catch (err) {
      setReportMsg(err.response?.data?.detail || 'Could not submit report.')
    }
  }

  if (!question) {
    return <div className="py-16 text-center text-sm text-zinc-400">Loading problem...</div>
  }

  return (
    <div className="space-y-4 animate-fade-in">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Link
            to="/pool"
            className="p-2 rounded-xl bg-[#121218] border border-[#262633] text-zinc-400 hover:text-white"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div>
            <h1 className="text-lg sm:text-xl font-bold text-white">{question.title}</h1>
            <div className="flex items-center gap-2 text-xs text-zinc-400 mt-0.5">
              <span className="text-rose-400 font-semibold">{question.difficulty}</span>
              <span>•</span>
              <span>{question.topic}</span>
              <span>•</span>
              <span>by {question.author_username}</span>
              <span>•</span>
              <span>Max 5 Marks (TC1–5)</span>
            </div>
          </div>
        </div>

        <button
          onClick={() => setReportOpen(true)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#14141b] hover:bg-[#1b1b25] border border-[#272736] text-xs text-zinc-400 hover:text-rose-400"
        >
          <Flag className="w-3.5 h-3.5" />
          Report Issue
        </button>
      </div>

      {/* Split Screen */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-stretch">
        {/* Left: Problem Statement & Visible Test Case */}
        <div className="lg:col-span-5 bg-[#111116] border border-[#262633] rounded-xl flex flex-col max-h-[620px]">
          <div className="flex border-b border-[#262633] px-2 pt-2 gap-1">
            <button
              onClick={() => setActiveTab('problem')}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-t-lg border-b-2 transition-colors ${
                activeTab === 'problem'
                  ? 'border-rose-500 text-white bg-[#171720]'
                  : 'border-transparent text-zinc-400 hover:text-zinc-200'
              }`}
            >
              <BookOpen className="w-3.5 h-3.5" />
              Problem
            </button>
            <button
              onClick={() => setActiveTab('submissions')}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-t-lg border-b-2 transition-colors ${
                activeTab === 'submissions'
                  ? 'border-rose-500 text-white bg-[#171720]'
                  : 'border-transparent text-zinc-400 hover:text-zinc-200'
              }`}
            >
              <History className="w-3.5 h-3.5" />
              My Submissions ({submissions.length})
            </button>
          </div>

          <div className="p-5 overflow-y-auto space-y-4 text-sm">
            {activeTab === 'problem' ? (
              <>
                <div className="text-zinc-200 leading-relaxed whitespace-pre-wrap">
                  {question.problem_statement}
                </div>
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                    Input Format
                  </h3>
                  <p className="text-xs text-zinc-300 whitespace-pre-wrap">{question.input_format}</p>
                </div>
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                    Output Format
                  </h3>
                  <p className="text-xs text-zinc-300 whitespace-pre-wrap">{question.output_format}</p>
                </div>
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                    Constraints
                  </h3>
                  <pre className="p-2.5 rounded-lg bg-[#09090c] border border-[#242430] text-xs font-mono text-rose-300 whitespace-pre-wrap">
                    {question.constraints}
                  </pre>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                      Sample Input
                    </h3>
                    <pre className="p-2.5 rounded-lg bg-[#09090c] border border-[#242430] text-xs font-mono text-zinc-200 whitespace-pre-wrap">
                      {question.sample_input}
                    </pre>
                  </div>
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                      Sample Output
                    </h3>
                    <pre className="p-2.5 rounded-lg bg-[#09090c] border border-[#242430] text-xs font-mono text-zinc-200 whitespace-pre-wrap">
                      {question.sample_output}
                    </pre>
                  </div>
                </div>
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                    Explanation
                  </h3>
                  <p className="text-xs text-zinc-300 whitespace-pre-wrap">{question.explanation}</p>
                </div>

                {question.visible_test_case && (
                  <div className="p-3 rounded-xl bg-[#0c0c11] border border-[#262633]">
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-sky-400 mb-2">
                      <Eye className="w-3.5 h-3.5" />
                      Visible Test Case #6 (0 Marks)
                    </div>
                    <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                      <div>
                        <span className="text-[11px] text-zinc-500 block">Input</span>
                        <pre className="mt-0.5 p-2 rounded bg-[#08080b] text-zinc-200 whitespace-pre-wrap">
                          {question.visible_test_case.input_data}
                        </pre>
                      </div>
                      <div>
                        <span className="text-[11px] text-zinc-500 block">Expected</span>
                        <pre className="mt-0.5 p-2 rounded bg-[#08080b] text-zinc-200 whitespace-pre-wrap">
                          {question.visible_test_case.expected_output}
                        </pre>
                      </div>
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div className="space-y-3">
                {submissions.length === 0 ? (
                  <div className="text-xs text-zinc-500 py-8 text-center">
                    No submissions yet for this problem.
                  </div>
                ) : (
                  submissions.map((s) => (
                    <div
                      key={s.submission_id}
                      className="p-3 rounded-xl bg-[#0c0c11] border border-[#262633] space-y-2"
                    >
                      <div className="flex items-center justify-between text-xs">
                        <span
                          className={`font-semibold ${
                            s.status === 'Accepted' ? 'text-emerald-400' : 'text-rose-400'
                          }`}
                        >
                          {s.status}
                        </span>
                        <span className="font-mono text-zinc-300">Score: {s.score}/5</span>
                      </div>
                      <div className="flex items-center justify-between text-[11px] text-zinc-500">
                        <span>
                          TC1–5: {s.passed_scored_count}/5 • TC6: {s.tc6_passed ? 'Passed' : 'Failed'}
                        </span>
                        <button
                          onClick={() => setCode(s.source_code || DEFAULT_C_BOILERPLATE)}
                          className="text-rose-400 hover:text-rose-300 font-semibold"
                        >
                          Load into Editor
                        </button>
                      </div>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        </div>

        {/* Right: Monaco C Editor */}
        <div className="lg:col-span-7 h-[520px] lg:h-[620px]">
          <CodeEditorPane
            code={code}
            onChange={setCode}
            onRun={handleRun}
            onSubmit={handleSubmit}
            running={running}
            submitting={submitting}
          />
        </div>
      </div>

      {/* Bottom: Output Console */}
      <OutputConsole result={evalResult} loading={running || submitting} error={evalError} />

      {reportOpen && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-[#111116] border border-[#262633] rounded-2xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-white">Report Question</h3>
              <button onClick={() => setReportOpen(false)} className="text-zinc-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleReportSubmit} className="space-y-3">
              <div>
                <label className="block text-xs text-zinc-400 mb-1">Reason</label>
                <select
                  value={reportReason}
                  onChange={(e) => setReportReason(e.target.value)}
                  className="w-full px-3 py-2 bg-[#0a0a0e] border border-[#262633] rounded-xl text-sm text-white"
                >
                  <option>Incorrect test case</option>
                  <option>Unclear problem statement</option>
                  <option>Duplicate question</option>
                  <option>Inappropriate content</option>
                </select>
              </div>
              <div>
                <label className="block text-xs text-zinc-400 mb-1">Details</label>
                <textarea
                  rows={3}
                  value={reportDetails}
                  onChange={(e) => setReportDetails(e.target.value)}
                  placeholder="Describe the issue..."
                  className="w-full px-3 py-2 bg-[#0a0a0e] border border-[#262633] rounded-xl text-sm text-white"
                />
              </div>
              {reportMsg && <div className="text-xs text-emerald-400">{reportMsg}</div>}
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setReportOpen(false)}
                  className="px-3.5 py-2 rounded-xl bg-[#1a1a24] text-xs text-zinc-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-xs font-semibold text-white"
                >
                  Submit Report
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
