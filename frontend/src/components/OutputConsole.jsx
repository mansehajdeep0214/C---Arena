import React from 'react'
import { CheckCircle2, XCircle, Clock, AlertTriangle, Terminal, Lock, Eye } from 'lucide-react'

function StatusBadge({ status }) {
  const styles = {
    Accepted: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
    'Wrong Answer': 'bg-rose-500/15 text-rose-400 border-rose-500/30',
    'Compilation Error': 'bg-amber-500/15 text-amber-400 border-amber-500/30',
    'Runtime Error': 'bg-orange-500/15 text-orange-400 border-orange-500/30',
    'Time Limit Exceeded': 'bg-purple-500/15 text-purple-400 border-purple-500/30',
  }
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold rounded-md border ${
        styles[status] || 'bg-zinc-800 text-zinc-300 border-zinc-700'
      }`}
    >
      {status === 'Accepted' && <CheckCircle2 className="w-3.5 h-3.5" />}
      {status === 'Wrong Answer' && <XCircle className="w-3.5 h-3.5" />}
      {status === 'Time Limit Exceeded' && <Clock className="w-3.5 h-3.5" />}
      {(status === 'Compilation Error' || status === 'Runtime Error') && (
        <AlertTriangle className="w-3.5 h-3.5" />
      )}
      {status}
    </span>
  )
}

export default function OutputConsole({ result, loading, error }) {
  if (loading) {
    return (
      <div className="bg-[#0d0d12] border border-[#262633] rounded-xl p-4 flex items-center gap-3 text-sm text-zinc-400">
        <div className="w-4 h-4 border-2 border-rose-500 border-t-transparent rounded-full animate-spin" />
        <span>Compiling with GCC and running inside isolated sandbox...</span>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-[#0d0d12] border border-rose-500/40 rounded-xl p-4 text-sm text-rose-300">
        <div className="font-semibold mb-1">Execution Error</div>
        <div className="text-xs font-mono whitespace-pre-wrap">{error}</div>
      </div>
    )
  }

  if (!result) {
    return (
      <div className="bg-[#0d0d12] border border-[#262633] rounded-xl p-4 flex items-center gap-2.5 text-xs text-zinc-500">
        <Terminal className="w-4 h-4 text-zinc-600" />
        <span>Output console ready. Click &ldquo;Run Code&rdquo; to test or &ldquo;Submit Code&rdquo; to grade.</span>
      </div>
    )
  }

  const visibleCase = result.cases?.find((c) => !c.is_hidden || c.case_number === 6)
  const hiddenCases = result.cases?.filter((c) => c.case_number <= 5) || []

  return (
    <div className="bg-[#0d0d12] border border-[#262633] rounded-xl overflow-hidden animate-fade-in">
      <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 bg-[#121218] border-b border-[#262633]">
        <div className="flex items-center gap-3">
          <StatusBadge status={result.status} />
          <span className="text-xs font-semibold text-white">
            Score: <span className="text-rose-400">{result.score} / 5</span>
          </span>
          <span className="text-xs text-zinc-400">
            Scored Cases: {result.passed_scored_count} passed, {result.failed_scored_count} failed
          </span>
        </div>
        <div className="flex items-center gap-3 text-xs text-zinc-400 font-mono">
          <span>TC6 (0 marks): {result.tc6_passed ? 'Passed' : 'Failed'}</span>
          <span>{result.execution_time_ms} ms</span>
        </div>
      </div>

      <div className="p-4 space-y-4">
        {result.compile_output && (
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-amber-400 mb-1.5">
              Compiler Output
            </div>
            <pre className="p-3 rounded-lg bg-[#09090c] border border-[#262633] text-xs font-mono text-zinc-300 whitespace-pre-wrap overflow-x-auto">
              {result.compile_output}
            </pre>
          </div>
        )}

        {/* Hidden Test Cases Summary (TC1-5) — NEVER reveals hidden inputs/outputs */}
        <div>
          <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-2">
            <Lock className="w-3.5 h-3.5 text-rose-500" />
            Hidden Scored Test Cases (1 Mark Each)
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
            {hiddenCases.map((tc) => (
              <div
                key={tc.case_number}
                className={`p-2.5 rounded-lg border text-xs ${
                  tc.passed
                    ? 'bg-emerald-500/10 border-emerald-500/25 text-emerald-300'
                    : 'bg-rose-500/10 border-rose-500/25 text-rose-300'
                }`}
              >
                <div className="flex items-center justify-between font-semibold">
                  <span>TC {tc.case_number}</span>
                  <span>{tc.marks_awarded}/1</span>
                </div>
                <div className="text-[11px] opacity-85 mt-0.5 truncate">{tc.status}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Visible Test Case (TC6 — 0 Marks) */}
        {visibleCase && (
          <div>
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-400">
                <Eye className="w-3.5 h-3.5 text-sky-400" />
                Visible Test Case #6 (0 Marks)
              </div>
              <span
                className={`text-xs font-semibold ${
                  visibleCase.passed ? 'text-emerald-400' : 'text-rose-400'
                }`}
              >
                {visibleCase.status} (0/0 marks)
              </span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5">
              <div className="p-2.5 rounded-lg bg-[#09090c] border border-[#262633]">
                <div className="text-[11px] text-zinc-500 mb-1">Input</div>
                <pre className="text-xs font-mono text-zinc-200 whitespace-pre-wrap">
                  {visibleCase.input_data ?? ''}
                </pre>
              </div>
              <div className="p-2.5 rounded-lg bg-[#09090c] border border-[#262633]">
                <div className="text-[11px] text-zinc-500 mb-1">Expected Output</div>
                <pre className="text-xs font-mono text-zinc-200 whitespace-pre-wrap">
                  {visibleCase.expected_output ?? ''}
                </pre>
              </div>
              <div className="p-2.5 rounded-lg bg-[#09090c] border border-[#262633]">
                <div className="text-[11px] text-zinc-500 mb-1">Your Output</div>
                <pre className="text-xs font-mono text-zinc-200 whitespace-pre-wrap">
                  {visibleCase.actual_output ?? ''}
                </pre>
                {visibleCase.stderr && (
                  <pre className="text-xs font-mono text-rose-400 whitespace-pre-wrap mt-1 pt-1 border-t border-[#262633]">
                    {visibleCase.stderr}
                  </pre>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
