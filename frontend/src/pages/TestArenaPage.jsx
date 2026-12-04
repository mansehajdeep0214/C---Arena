import React, { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  PlayCircle,
  Clock,
  ChevronLeft,
  ChevronRight,
  CheckCircle2,
  Eye,
  AlertTriangle,
  ShieldCheck,
} from 'lucide-react'
import api from '../services/api'
import CodeEditorPane, { DEFAULT_C_BOILERPLATE } from '../components/CodeEditorPane'
import OutputConsole from '../components/OutputConsole'

function formatTimer(sec) {
  const s = Math.max(0, sec)
  const mins = Math.floor(s / 60)
  const rem = s % 60
  return `${String(mins).padStart(2, '0')}:${String(rem).padStart(2, '0')}`
}

export default function TestArenaPage() {
  const { id } = useParams()
  const navigate = useNavigate()

  const [session, setSession] = useState(null)
  const [activeTest, setActiveTest] = useState(null)
  const [currentIndex, setCurrentIndex] = useState(0)
  const [codeByQuestion, setCodeByQuestion] = useState({})
  const [resultByQuestion, setResultByQuestion] = useState({})
  const [evalError, setEvalError] = useState('')
  const [running, setRunning] = useState(false)
  const [submittingCode, setSubmittingCode] = useState(false)
  const [submittingTest, setSubmittingTest] = useState(false)
  const [confirmOpen, setConfirmOpen] = useState(false)
  const [remainingSec, setRemainingSec] = useState(0)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const hydrateSession = (data) => {
    setSession(data)
    setRemainingSec(data.remaining_seconds)
    const initialCodes = {}
    for (const q of data.questions) {
      initialCodes[q.question_id] = q.latest_source_code || DEFAULT_C_BOILERPLATE
    }
    setCodeByQuestion((prev) => ({ ...initialCodes, ...prev }))
  }

  useEffect(() => {
    setLoading(true)
    if (id) {
      api
        .get(`/tests/${id}`)
        .then(({ data }) => {
          if (data.status !== 'in_progress') {
            navigate(`/tests/${data.id}/results`, { replace: true })
            return
          }
          hydrateSession(data)
        })
        .catch((e) => setError(e.response?.data?.detail || 'Could not load test session.'))
        .finally(() => setLoading(false))
    } else {
      api
        .get('/tests/active')
        .then(({ data }) => setActiveTest(data))
        .finally(() => setLoading(false))
    }
  }, [id, navigate])

  useEffect(() => {
    if (!session || session.status !== 'in_progress') return
    const timer = setInterval(() => {
      setRemainingSec((prev) => {
        if (prev <= 1) {
          clearInterval(timer)
          api.post(`/tests/${session.id}/submit`).then(() => {
            navigate(`/tests/${session.id}/results`, { replace: true })
          })
          return 0
        }
        return prev - 1
      })
    }, 1000)
    return () => clearInterval(timer)
  }, [session, navigate])

  const handleStartTest = async () => {
    setError('')
    setLoading(true)
    try {
      const { data } = await api.post('/tests/start')
      navigate(`/test/${data.id}`, { replace: true })
    } catch (e) {
      setError(e.response?.data?.detail || 'Unable to start test.')
      setLoading(false)
    }
  }

  const handleFinalSubmitTest = async () => {
    if (!session) return
    setSubmittingTest(true)
    try {
      await api.post(`/tests/${session.id}/submit`)
      navigate(`/tests/${session.id}/results`, { replace: true })
    } catch (e) {
      setError(e.response?.data?.detail || 'Failed to submit test.')
      setSubmittingTest(false)
      setConfirmOpen(false)
    }
  }

  if (loading) {
    return <div className="py-16 text-center text-sm text-zinc-400">Preparing Test Arena...</div>
  }

  // Pre-start screen
  if (!id || !session) {
    return (
      <div className="max-w-2xl mx-auto py-8 animate-fade-in">
        <div className="bg-[#111116] border border-[#262633] rounded-2xl p-7 space-y-6">
          <div>
            <span className="px-2.5 py-1 text-xs font-semibold uppercase tracking-wider rounded-md bg-rose-500/15 text-rose-400 border border-rose-500/30">
              Timed Assessment
            </span>
            <h1 className="text-2xl font-bold text-white mt-3">Start Randomized C-Arena Test</h1>
            <p className="text-sm text-zinc-400 mt-1">
              Test your C programming skills under timed, sandboxed judging conditions.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div className="p-3.5 rounded-xl bg-[#0a0a0e] border border-[#22222e]">
              <div className="font-semibold text-white">5 Unique Questions</div>
              <div className="text-zinc-400 mt-0.5">
                Randomly drawn from published pool, preferring unseen problems.
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#0a0a0e] border border-[#22222e]">
              <div className="font-semibold text-white">25 Maximum Marks</div>
              <div className="text-zinc-400 mt-0.5">
                5 marks per question (TC1–5 hidden = 1 mark each, TC6 visible = 0 marks).
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#0a0a0e] border border-[#22222e]">
              <div className="font-semibold text-white">60 Minute Duration</div>
              <div className="text-zinc-400 mt-0.5">
                Persistent session timer with automatic submission on timeout.
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#0a0a0e] border border-[#22222e]">
              <div className="font-semibold text-white">Locked Versions</div>
              <div className="text-zinc-400 mt-0.5">
                Question versions are frozen when your test starts.
              </div>
            </div>
          </div>

          {error && (
            <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300">
              {error}
            </div>
          )}

          {activeTest ? (
            <div className="flex flex-col sm:flex-row gap-3">
              <button
                onClick={() => navigate(`/test/${activeTest.id}`)}
                className="flex-1 inline-flex items-center justify-center gap-2 py-3 px-5 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-sm font-semibold shadow-crimson"
              >
                <PlayCircle className="w-4 h-4" />
                Resume Active Test #{activeTest.id}
              </button>
            </div>
          ) : (
            <button
              onClick={handleStartTest}
              className="w-full inline-flex items-center justify-center gap-2 py-3 px-5 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-sm font-semibold shadow-crimson transition-all"
            >
              <PlayCircle className="w-4 h-4" />
              Start 60-Minute Test Now
            </button>
          )}
        </div>
      </div>
    )
  }

  const currentItem = session.questions[currentIndex]
  const currentQuestion = currentItem.question
  const currentCode = codeByQuestion[currentItem.question_id] ?? DEFAULT_C_BOILERPLATE

  const handleRunCode = async () => {
    setRunning(true)
    setEvalError('')
    try {
      const { data } = await api.post('/submissions/run', {
        question_id: currentItem.question_id,
        source_code: currentCode,
        test_session_id: session.id,
      })
      setResultByQuestion((prev) => ({ ...prev, [currentItem.question_id]: data }))
    } catch (e) {
      setEvalError(e.response?.data?.detail || 'Execution failed.')
    } finally {
      setRunning(false)
    }
  }

  const handleSubmitQuestionCode = async () => {
    setSubmittingCode(true)
    setEvalError('')
    try {
      const { data } = await api.post('/submissions/submit', {
        question_id: currentItem.question_id,
        source_code: currentCode,
        test_session_id: session.id,
      })
      setResultByQuestion((prev) => ({ ...prev, [currentItem.question_id]: data }))
      // Refresh session state to update answered/best_score indicators
      const refreshed = await api.get(`/tests/${session.id}`)
      setSession(refreshed.data)
    } catch (e) {
      setEvalError(e.response?.data?.detail || 'Submission failed.')
    } finally {
      setSubmittingCode(false)
    }
  }

  return (
    <div className="space-y-4 animate-fade-in">
      {/* Top Assessment Bar */}
      <div className="bg-[#111116] border border-[#262633] rounded-2xl p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 flex-wrap">
          {session.questions.map((q, idx) => {
            const isActive = idx === currentIndex
            return (
              <button
                key={q.question_id}
                onClick={() => {
                  setCurrentIndex(idx)
                  setEvalError('')
                }}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition-all flex items-center gap-1.5 ${
                  isActive
                    ? 'bg-rose-600 text-white border-rose-500 shadow-crimson'
                    : q.answered
                    ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30 hover:bg-emerald-500/25'
                    : 'bg-[#171720] text-zinc-400 border-[#282836] hover:text-white'
                }`}
              >
                <span>Q{idx + 1}</span>
                {q.answered && <CheckCircle2 className="w-3 h-3" />}
                <span className="text-[10px] opacity-80">({q.best_score}/5)</span>
              </button>
            )
          })}
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1">
            <button
              onClick={() => setCurrentIndex((i) => Math.max(0, i - 1))}
              disabled={currentIndex === 0}
              className="p-1.5 rounded-lg bg-[#171720] border border-[#282836] text-zinc-300 disabled:opacity-40"
              title="Previous Question"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <button
              onClick={() => setCurrentIndex((i) => Math.min(session.questions.length - 1, i + 1))}
              disabled={currentIndex === session.questions.length - 1}
              className="p-1.5 rounded-lg bg-[#171720] border border-[#282836] text-zinc-300 disabled:opacity-40"
              title="Next Question"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>

          <div
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border font-mono text-xs font-semibold ${
              remainingSec < 300
                ? 'bg-rose-500/15 border-rose-500/40 text-rose-300 animate-pulse'
                : 'bg-[#16161f] border-[#282836] text-zinc-200'
            }`}
          >
            <Clock className="w-3.5 h-3.5 text-rose-400" />
            {formatTimer(remainingSec)}
          </div>

          <button
            onClick={() => setConfirmOpen(true)}
            className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold shadow-crimson"
          >
            <ShieldCheck className="w-3.5 h-3.5" />
            Submit Test
          </button>
        </div>
      </div>

      {/* Split Screen Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-5 bg-[#111116] border border-[#262633] rounded-xl p-5 space-y-4 max-h-[600px] overflow-y-auto text-sm">
          <div>
            <div className="flex items-center justify-between text-xs text-zinc-400 mb-1">
              <span>
                Question {currentIndex + 1} of {session.questions.length}
              </span>
              <span className="text-rose-400 font-semibold">
                {currentQuestion.difficulty} • {currentQuestion.topic}
              </span>
            </div>
            <h2 className="text-lg font-bold text-white">{currentQuestion.title}</h2>
          </div>

          <div className="text-zinc-200 whitespace-pre-wrap leading-relaxed">
            {currentQuestion.problem_statement}
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase text-zinc-400 mb-1">Input Format</h3>
            <p className="text-xs text-zinc-300 whitespace-pre-wrap">{currentQuestion.input_format}</p>
          </div>
          <div>
            <h3 className="text-xs font-semibold uppercase text-zinc-400 mb-1">Output Format</h3>
            <p className="text-xs text-zinc-300 whitespace-pre-wrap">{currentQuestion.output_format}</p>
          </div>
          <div>
            <h3 className="text-xs font-semibold uppercase text-zinc-400 mb-1">Constraints</h3>
            <pre className="p-2.5 rounded-lg bg-[#09090c] border border-[#242430] text-xs font-mono text-rose-300 whitespace-pre-wrap">
              {currentQuestion.constraints}
            </pre>
          </div>
          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <h3 className="text-xs font-semibold uppercase text-zinc-400 mb-1">Sample Input</h3>
              <pre className="p-2.5 rounded-lg bg-[#09090c] border border-[#242430] text-xs font-mono text-zinc-200 whitespace-pre-wrap">
                {currentQuestion.sample_input}
              </pre>
            </div>
            <div>
              <h3 className="text-xs font-semibold uppercase text-zinc-400 mb-1">Sample Output</h3>
              <pre className="p-2.5 rounded-lg bg-[#09090c] border border-[#242430] text-xs font-mono text-zinc-200 whitespace-pre-wrap">
                {currentQuestion.sample_output}
              </pre>
            </div>
          </div>

          {currentQuestion.visible_test_case && (
            <div className="p-3 rounded-xl bg-[#0b0b10] border border-[#262633]">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-sky-400 mb-2">
                <Eye className="w-3.5 h-3.5" />
                Visible Test Case #6 (0 Marks)
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                <pre className="p-2 rounded bg-[#07070a] text-zinc-200 whitespace-pre-wrap">
                  {currentQuestion.visible_test_case.input_data}
                </pre>
                <pre className="p-2 rounded bg-[#07070a] text-zinc-200 whitespace-pre-wrap">
                  {currentQuestion.visible_test_case.expected_output}
                </pre>
              </div>
            </div>
          )}
        </div>

        <div className="lg:col-span-7 h-[520px] lg:h-[600px]">
          <CodeEditorPane
            code={currentCode}
            onChange={(val) =>
              setCodeByQuestion((prev) => ({ ...prev, [currentItem.question_id]: val }))
            }
            onRun={handleRunCode}
            onSubmit={handleSubmitQuestionCode}
            running={running}
            submitting={submittingCode}
            submitLabel="Save & Judge Answer"
          />
        </div>
      </div>

      <OutputConsole
        result={resultByQuestion[currentItem.question_id]}
        loading={running || submittingCode}
        error={evalError}
      />

      {confirmOpen && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-[#111116] border border-[#262633] rounded-2xl p-6 space-y-4">
            <div className="flex items-center gap-3 text-amber-400">
              <AlertTriangle className="w-6 h-6 shrink-0" />
              <h3 className="text-lg font-bold text-white">Submit Final Test?</h3>
            </div>
            <p className="text-sm text-zinc-300">
              You have answered{' '}
              <span className="font-semibold text-white">
                {session.questions.filter((q) => q.answered).length} of {session.questions.length}
              </span>{' '}
              questions. Once submitted, you cannot edit answers for this session.
            </p>
            <div className="flex justify-end gap-2.5 pt-2">
              <button
                onClick={() => setConfirmOpen(false)}
                className="px-4 py-2 rounded-xl bg-[#1a1a24] text-xs font-semibold text-zinc-300"
              >
                Continue Test
              </button>
              <button
                onClick={handleFinalSubmitTest}
                disabled={submittingTest}
                className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-xs font-semibold text-white disabled:opacity-50"
              >
                {submittingTest ? 'Finalizing...' : 'Confirm & Submit Test'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
