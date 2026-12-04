import React, { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  CheckCircle2,
  Eye,
  Lock,
  Play,
  Save,
  Send,
  ShieldCheck,
  AlertCircle,
} from 'lucide-react'
import api from '../services/api'
import CodeEditorPane, { DEFAULT_C_BOILERPLATE } from '../components/CodeEditorPane'

const EMPTY_TEST_CASES = [1, 2, 3, 4, 5, 6].map((num) => ({
  case_number: num,
  input_data: '',
  expected_output: '',
}))

export default function UploadQuestionPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const isEditing = Boolean(id)

  const [form, setForm] = useState({
    title: '',
    difficulty: 'Easy',
    topic: 'Loops',
    problem_statement: '',
    input_format: '',
    output_format: '',
    constraints: '',
    sample_input: '',
    sample_output: '',
    explanation: '',
    test_cases: EMPTY_TEST_CASES,
  })
  const [questionId, setQuestionId] = useState(id ? Number(id) : null)
  const [isValidated, setIsValidated] = useState(false)
  const [statusLabel, setStatusLabel] = useState('draft')
  const [previewOpen, setPreviewOpen] = useState(false)
  const [refCode, setRefCode] = useState(DEFAULT_C_BOILERPLATE)
  const [valResult, setValResult] = useState(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!id) return
    api
      .get(`/questions/${id}/manage`)
      .then(({ data }) => {
        setQuestionId(data.id)
        setIsValidated(data.is_validated_by_author)
        setStatusLabel(data.status)
        setForm({
          title: data.title,
          difficulty: data.difficulty,
          topic: data.topic,
          problem_statement: data.problem_statement,
          input_format: data.input_format,
          output_format: data.output_format,
          constraints: data.constraints,
          sample_input: data.sample_input,
          sample_output: data.sample_output,
          explanation: data.explanation,
          test_cases:
            data.test_cases?.length === 6
              ? data.test_cases.map((tc) => ({
                  case_number: tc.case_number,
                  input_data: tc.input_data,
                  expected_output: tc.expected_output,
                }))
              : EMPTY_TEST_CASES,
        })
      })
      .catch((err) => setError(err.response?.data?.detail || 'Could not load question.'))
  }, [id])

  const updateField = (field) => (e) => {
    setForm((prev) => ({ ...prev, [field]: e.target.value }))
    setIsValidated(false)
  }

  const updateTestCase = (idx, key, val) => {
    setForm((prev) => {
      const next = [...prev.test_cases]
      next[idx] = { ...next[idx], [key]: val }
      return { ...prev, test_cases: next }
    })
    setIsValidated(false)
  }

  const validateFieldsLocally = () => {
    if (form.title.trim().length < 3) return 'Title must be at least 3 characters.'
    if (form.problem_statement.trim().length < 10) return 'Problem statement must be at least 10 characters.'
    if (!form.input_format.trim() || !form.output_format.trim() || !form.constraints.trim()) {
      return 'Input format, output format, and constraints are required.'
    }
    if (!form.sample_output.trim() || !form.explanation.trim()) {
      return 'Sample output and explanation are required.'
    }
    if (form.test_cases.length !== 6) return 'Exactly 6 test cases are required.'
    for (const tc of form.test_cases) {
      if (!tc.expected_output || !tc.expected_output.trim()) {
        return `Test case #${tc.case_number} must have a non-empty expected output.`
      }
    }
    return null
  }

  const handleValidateTestCases = () => {
    setError('')
    setMessage('')
    const err = validateFieldsLocally()
    if (err) {
      setError(err)
    } else {
      setMessage('All 6 test cases and problem fields are complete and properly structured.')
    }
  }

  const saveDraft = async () => {
    setError('')
    setMessage('')
    const err = validateFieldsLocally()
    if (err) {
      setError(err)
      return null
    }
    setBusy(true)
    try {
      let data
      if (questionId) {
        const res = await api.put(`/questions/${questionId}`, form)
        data = res.data
      } else {
        const res = await api.post('/questions', form)
        data = res.data
        setQuestionId(data.id)
      }
      setStatusLabel(data.status)
      setIsValidated(data.is_validated_by_author)
      setMessage(`Saved as draft (Question #${data.id}, v${data.version_number}).`)
      return data.id
    } catch (e) {
      const detail = e.response?.data?.detail
      setError(Array.isArray(detail) ? detail.map((d) => d.msg).join(', ') : detail || 'Failed to save draft.')
      return null
    } finally {
      setBusy(false)
    }
  }

  const handleTestReferenceSolution = async () => {
    setError('')
    setMessage('')
    let targetId = questionId
    if (!targetId) {
      targetId = await saveDraft()
      if (!targetId) return
    } else {
      // Ensure latest test cases are saved before running reference validation
      targetId = await saveDraft()
      if (!targetId) return
    }

    setBusy(true)
    try {
      const { data } = await api.post(`/questions/${targetId}/validate`, {
        source_code: refCode,
      })
      setValResult(data)
      if (data.status === 'Accepted' && data.score === 5 && data.tc6_passed) {
        setIsValidated(true)
        setMessage('Reference solution passed all 6 test cases! Ready to publish for moderation.')
      } else {
        setIsValidated(false)
        setError(`Reference solution scored ${data.score}/5 (TC6: ${data.tc6_passed ? 'Passed' : 'Failed'}). All 6 cases must pass before publishing.`)
      }
    } catch (e) {
      setError(e.response?.data?.detail || 'Validation failed.')
    } finally {
      setBusy(false)
    }
  }

  const handlePublish = async () => {
    setError('')
    setMessage('')
    if (!questionId) {
      setError('Please save your draft and validate your reference solution first.')
      return
    }
    setBusy(true)
    try {
      const { data } = await api.post(`/questions/${questionId}/publish`)
      setStatusLabel(data.status)
      setMessage(data.message)
      setTimeout(() => navigate('/contributions'), 1200)
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not publish question.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">
            {isEditing ? `Edit Question #${id}` : 'Upload C Programming Question'}
          </h1>
          <p className="text-sm text-zinc-400 mt-1">
            Every question requires 6 test cases: TC1–5 hidden (1 mark each) and TC6 visible (0 marks).
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setPreviewOpen(!previewOpen)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#16161f] hover:bg-[#1e1e2a] border border-[#2a2a38] text-xs font-semibold text-zinc-200"
          >
            <Eye className="w-3.5 h-3.5" />
            {previewOpen ? 'Hide Preview' : 'Preview Question'}
          </button>
          <button
            type="button"
            onClick={handleValidateTestCases}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#16161f] hover:bg-[#1e1e2a] border border-[#2a2a38] text-xs font-semibold text-zinc-200"
          >
            <ShieldCheck className="w-3.5 h-3.5 text-sky-400" />
            Validate Test Cases
          </button>
          <button
            type="button"
            onClick={saveDraft}
            disabled={busy}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#1a1a24] hover:bg-[#242432] border border-[#2f2f40] text-xs font-semibold text-white disabled:opacity-50"
          >
            <Save className="w-3.5 h-3.5" />
            Save Draft
          </button>
          <button
            type="button"
            onClick={handlePublish}
            disabled={busy || !isValidated}
            title={!isValidated ? 'Validate your reference solution against all 6 cases first' : 'Submit for moderation'}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-xs font-semibold text-white shadow-crimson disabled:opacity-40"
          >
            <Send className="w-3.5 h-3.5" />
            Publish Question
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {message && (
        <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{message}</span>
        </div>
      )}

      {previewOpen && (
        <div className="p-6 rounded-2xl bg-[#111116] border border-rose-500/30 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-rose-400">
              Question Preview ({statusLabel})
            </span>
            <span className="text-xs text-zinc-400">
              {form.difficulty} • {form.topic}
            </span>
          </div>
          <h2 className="text-xl font-bold text-white">{form.title || 'Untitled Question'}</h2>
          <p className="text-sm text-zinc-300 whitespace-pre-wrap">{form.problem_statement}</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 text-xs">
            <div className="p-3 rounded-xl bg-[#09090c] border border-[#242430]">
              <div className="text-zinc-500 mb-1">Input Format</div>
              <div className="text-zinc-200 whitespace-pre-wrap">{form.input_format}</div>
            </div>
            <div className="p-3 rounded-xl bg-[#09090c] border border-[#242430]">
              <div className="text-zinc-500 mb-1">Output Format</div>
              <div className="text-zinc-200 whitespace-pre-wrap">{form.output_format}</div>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Metadata & Problem Spec */}
        <div className="lg:col-span-7 space-y-5 bg-[#111116] border border-[#242430] rounded-2xl p-5">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="sm:col-span-3">
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Question Title
              </label>
              <input
                type="text"
                value={form.title}
                onChange={updateField('title')}
                placeholder="e.g., Reverse an Integer Array"
                className="w-full px-3.5 py-2 bg-[#09090c] border border-[#262633] focus:border-rose-500 rounded-xl text-sm text-white outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Difficulty
              </label>
              <select
                value={form.difficulty}
                onChange={updateField('difficulty')}
                className="w-full px-3 py-2 bg-[#09090c] border border-[#262633] rounded-xl text-sm text-white outline-none"
              >
                <option value="Easy">Easy</option>
                <option value="Medium">Medium</option>
                <option value="Hard">Hard</option>
              </select>
            </div>

            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Topic
              </label>
              <input
                type="text"
                value={form.topic}
                onChange={updateField('topic')}
                placeholder="Basic I/O, Loops, Arrays, Strings, Functions..."
                className="w-full px-3.5 py-2 bg-[#09090c] border border-[#262633] focus:border-rose-500 rounded-xl text-sm text-white outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
              Problem Statement
            </label>
            <textarea
              rows={4}
              value={form.problem_statement}
              onChange={updateField('problem_statement')}
              placeholder="Describe the C programming problem clearly..."
              className="w-full px-3.5 py-2 bg-[#09090c] border border-[#262633] focus:border-rose-500 rounded-xl text-sm text-white outline-none"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Input Format
              </label>
              <textarea
                rows={2}
                value={form.input_format}
                onChange={updateField('input_format')}
                className="w-full px-3 py-2 bg-[#09090c] border border-[#262633] rounded-xl text-sm text-white outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Output Format
              </label>
              <textarea
                rows={2}
                value={form.output_format}
                onChange={updateField('output_format')}
                className="w-full px-3 py-2 bg-[#09090c] border border-[#262633] rounded-xl text-sm text-white outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
              Constraints
            </label>
            <input
              type="text"
              value={form.constraints}
              onChange={updateField('constraints')}
              placeholder="1 <= N <= 10^5"
              className="w-full px-3.5 py-2 bg-[#09090c] border border-[#262633] rounded-xl text-sm font-mono text-white outline-none"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Sample Input
              </label>
              <textarea
                rows={2}
                value={form.sample_input}
                onChange={updateField('sample_input')}
                className="w-full px-3 py-2 bg-[#09090c] border border-[#262633] rounded-xl text-xs font-mono text-white outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Sample Output
              </label>
              <textarea
                rows={2}
                value={form.sample_output}
                onChange={updateField('sample_output')}
                className="w-full px-3 py-2 bg-[#09090c] border border-[#262633] rounded-xl text-xs font-mono text-white outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
              Explanation
            </label>
            <textarea
              rows={2}
              value={form.explanation}
              onChange={updateField('explanation')}
              className="w-full px-3.5 py-2 bg-[#09090c] border border-[#262633] rounded-xl text-sm text-white outline-none"
            />
          </div>
        </div>

        {/* Right: Exactly 6 Test Cases */}
        <div className="lg:col-span-5 space-y-3 bg-[#111116] border border-[#242430] rounded-2xl p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Test Case Suite (Exactly 6)</h2>
            <span className="text-[11px] text-zinc-400">TC1–5: 1 mark • TC6: 0 marks</span>
          </div>

          <div className="space-y-3 max-h-[680px] overflow-y-auto pr-1">
            {form.test_cases.map((tc, idx) => {
              const isHidden = tc.case_number <= 5
              return (
                <div
                  key={tc.case_number}
                  className={`p-3 rounded-xl border ${
                    isHidden
                      ? 'bg-[#0b0b10] border-[#262633]'
                      : 'bg-sky-950/15 border-sky-500/30'
                  }`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-white">
                      {isHidden ? (
                        <Lock className="w-3.5 h-3.5 text-rose-400" />
                      ) : (
                        <Eye className="w-3.5 h-3.5 text-sky-400" />
                      )}
                      Test Case #{tc.case_number}
                    </span>
                    <span
                      className={`text-[11px] font-semibold px-2 py-0.5 rounded ${
                        isHidden
                          ? 'bg-rose-500/15 text-rose-300'
                          : 'bg-sky-500/15 text-sky-300'
                      }`}
                    >
                      {isHidden ? 'Hidden • 1 Mark' : 'Visible • 0 Marks'}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="text-[10px] uppercase text-zinc-500">Input</label>
                      <textarea
                        rows={2}
                        value={tc.input_data}
                        onChange={(e) => updateTestCase(idx, 'input_data', e.target.value)}
                        className="w-full mt-0.5 p-2 rounded-lg bg-[#07070a] border border-[#22222d] text-xs font-mono text-zinc-100 outline-none focus:border-rose-500"
                      />
                    </div>
                    <div>
                      <label className="text-[10px] uppercase text-zinc-500">Expected Output</label>
                      <textarea
                        rows={2}
                        value={tc.expected_output}
                        onChange={(e) => updateTestCase(idx, 'expected_output', e.target.value)}
                        className="w-full mt-0.5 p-2 rounded-lg bg-[#07070a] border border-[#22222d] text-xs font-mono text-zinc-100 outline-none focus:border-rose-500"
                      />
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {/* Reference Solution Verification */}
      <div className="bg-[#111116] border border-[#242430] rounded-2xl p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-white">
              Step 2: Validate Reference C Solution
            </h2>
            <p className="text-xs text-zinc-400">
              Compile and run your reference C solution against all 6 test cases before submitting for moderation.
            </p>
          </div>
          <div className="flex items-center gap-3">
            {isValidated && (
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-400">
                <CheckCircle2 className="w-4 h-4" />
                Verified (6/6 Passed)
              </span>
            )}
            <button
              type="button"
              onClick={handleTestReferenceSolution}
              disabled={busy}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5" />
              {busy ? 'Validating...' : 'Run Reference Solution'}
            </button>
          </div>
        </div>

        <div className="h-[300px]">
          <CodeEditorPane code={refCode} onChange={setRefCode} height="240px" />
        </div>

        {valResult && (
          <div className="p-4 rounded-xl bg-[#09090c] border border-[#262633] space-y-2">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-white">
                Result: {valResult.status} — Score {valResult.score}/5 (TC6:{' '}
                {valResult.tc6_passed ? 'Passed' : 'Failed'})
              </span>
              <span className="font-mono text-zinc-400">{valResult.execution_time_ms} ms</span>
            </div>
            {valResult.compile_output && (
              <pre className="text-xs font-mono text-amber-300 whitespace-pre-wrap">
                {valResult.compile_output}
              </pre>
            )}
            <div className="grid grid-cols-3 sm:grid-cols-6 gap-2 pt-1">
              {valResult.cases.map((c) => (
                <div
                  key={c.case_number}
                  className={`p-2 rounded-lg border text-xs ${
                    c.passed
                      ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                      : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
                  }`}
                >
                  <div className="font-semibold">TC {c.case_number}</div>
                  <div className="text-[11px]">{c.status}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
