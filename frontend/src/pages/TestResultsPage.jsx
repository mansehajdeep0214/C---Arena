import React, { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, Award, Clock, CheckCircle2, XCircle, Code2 } from 'lucide-react'
import api from '../services/api'

function formatDuration(sec) {
  const m = Math.floor(sec / 60)
  const s = sec % 60
  return `${m}m ${s}s`
}

export default function TestResultsPage() {
  const { id } = useParams()
  const [result, setResult] = useState(null)
  const [expandedQ, setExpandedQ] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .get(`/tests/${id}/results`)
      .then((res) => setResult(res.data))
      .catch((e) => setError(e.response?.data?.detail || 'Could not load results.'))
  }, [id])

  if (error) {
    return (
      <div className="p-6 rounded-2xl bg-rose-500/10 border border-rose-500/30 text-sm text-rose-300">
        {error}
      </div>
    )
  }

  if (!result) {
    return <div className="py-16 text-center text-sm text-zinc-400">Loading test results...</div>
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link
            to="/history"
            className="p-2 rounded-xl bg-[#121218] border border-[#262633] text-zinc-400 hover:text-white"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-white">Test Session #{result.id} Results</h1>
            <p className="text-xs text-zinc-400 mt-0.5">
              Completed {result.submitted_at ? new Date(result.submitted_at).toLocaleString() : '—'}
            </p>
          </div>
        </div>
        <span
          className={`px-3 py-1 rounded-lg text-xs font-semibold uppercase border ${
            result.status === 'completed'
              ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
              : 'bg-amber-500/15 text-amber-300 border-amber-500/30'
          }`}
        >
          {result.status.replace('_', ' ')}
        </span>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="p-5 rounded-2xl bg-[#111116] border border-rose-500/30">
          <div className="text-xs text-zinc-400 flex items-center gap-1.5">
            <Award className="w-4 h-4 text-rose-400" />
            Total Score
          </div>
          <div className="mt-2 text-2xl font-extrabold text-white">
            {result.total_score} <span className="text-sm font-normal text-zinc-500">/ {result.max_score}</span>
          </div>
        </div>

        <div className="p-5 rounded-2xl bg-[#111116] border border-[#242430]">
          <div className="text-xs text-zinc-400">Percentage</div>
          <div className="mt-2 text-2xl font-bold text-rose-400">{result.percentage}%</div>
        </div>

        <div className="p-5 rounded-2xl bg-[#111116] border border-[#242430]">
          <div className="text-xs text-zinc-400 flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            Passed Scored Cases
          </div>
          <div className="mt-2 text-2xl font-bold text-emerald-400">{result.total_passed_scored}</div>
        </div>

        <div className="p-5 rounded-2xl bg-[#111116] border border-[#242430]">
          <div className="text-xs text-zinc-400 flex items-center gap-1.5">
            <XCircle className="w-4 h-4 text-rose-400" />
            Failed Scored Cases
          </div>
          <div className="mt-2 text-2xl font-bold text-rose-400">{result.total_failed_scored}</div>
        </div>

        <div className="p-5 rounded-2xl bg-[#111116] border border-[#242430]">
          <div className="text-xs text-zinc-400 flex items-center gap-1.5">
            <Clock className="w-4 h-4 text-sky-400" />
            Time Taken
          </div>
          <div className="mt-2 text-2xl font-bold text-white">
            {formatDuration(result.time_taken_seconds)}
          </div>
        </div>
      </div>

      {/* Per-Question Breakdown */}
      <div className="bg-[#111116] border border-[#242430] rounded-2xl overflow-hidden">
        <div className="px-5 py-4 border-b border-[#242430]">
          <h2 className="text-base font-semibold text-white">Question-by-Question Breakdown</h2>
        </div>

        <div className="divide-y divide-[#1f1f2a]">
          {result.question_results.map((qr) => (
            <div key={qr.question_id} className="p-5 space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <div className="text-xs text-zinc-400">
                    Question #{qr.order_index} • {qr.difficulty} • {qr.topic}
                  </div>
                  <div className="text-base font-semibold text-white mt-0.5">{qr.title}</div>
                </div>

                <div className="flex flex-wrap items-center gap-3 text-xs">
                  <span className="px-2.5 py-1 rounded-lg bg-[#181822] border border-[#2a2a38] font-semibold text-white">
                    Score: <span className="text-rose-400">{qr.score}/5</span>
                  </span>
                  <span className="text-emerald-400">
                    Scored Passed: {qr.passed_scored_count}/5
                  </span>
                  <span className="text-rose-400">
                    Failed: {qr.failed_scored_count}
                  </span>
                  <span className="px-2.5 py-1 rounded-lg bg-sky-500/10 border border-sky-500/25 text-sky-300">
                    TC6 (0 marks):{' '}
                    {qr.tc6_passed === null
                      ? 'Not Run'
                      : qr.tc6_passed
                      ? 'Passed'
                      : 'Failed'}
                  </span>
                  {qr.source_code && (
                    <button
                      onClick={() =>
                        setExpandedQ(expandedQ === qr.question_id ? null : qr.question_id)
                      }
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#1a1a24] hover:bg-[#232330] text-zinc-200"
                    >
                      <Code2 className="w-3.5 h-3.5" />
                      {expandedQ === qr.question_id ? 'Hide Code' : 'View Code'}
                    </button>
                  )}
                </div>
              </div>

              {expandedQ === qr.question_id && qr.source_code && (
                <pre className="p-4 rounded-xl bg-[#08080b] border border-[#242430] text-xs font-mono text-zinc-200 overflow-x-auto">
                  {qr.source_code}
                </pre>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
