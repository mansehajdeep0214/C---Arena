import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Database,
  PlayCircle,
  TrendingUp,
  Award,
  FilePlus2,
  ClipboardCheck,
  ArrowRight,
  ShieldAlert,
} from 'lucide-react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'

export default function DashboardPage() {
  const { user } = useAuth()
  const [stats, setStats] = useState(null)
  const [activeTest, setActiveTest] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let mounted = true
    Promise.all([api.get('/auth/dashboard'), api.get('/tests/active')])
      .then(([dashRes, activeRes]) => {
        if (!mounted) return
        setStats(dashRes.data)
        setActiveTest(activeRes.data)
      })
      .finally(() => {
        if (mounted) setLoading(false)
      })
    return () => {
      mounted = false
    }
  }, [])

  const cards = [
    {
      label: 'Questions in Pool',
      value: stats?.total_questions_in_pool ?? 0,
      icon: Database,
      accent: 'text-rose-400 bg-rose-500/10 border-rose-500/20',
    },
    {
      label: 'Tests Attempted',
      value: stats?.tests_attempted ?? 0,
      icon: ClipboardCheck,
      accent: 'text-sky-400 bg-sky-500/10 border-sky-500/20',
    },
    {
      label: 'Average Score',
      value: `${stats?.average_score ?? 0} / 25`,
      icon: TrendingUp,
      accent: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
    },
    {
      label: 'Total Marks Earned',
      value: stats?.total_marks_earned ?? 0,
      icon: Award,
      accent: 'text-amber-400 bg-amber-500/10 border-amber-500/20',
    },
    {
      label: 'Questions Contributed',
      value: stats?.questions_contributed ?? 0,
      icon: FilePlus2,
      accent: 'text-purple-400 bg-purple-500/10 border-purple-500/20',
    },
  ]

  return (
    <div className="space-y-8 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
            Welcome back, <span className="text-rose-500">{user?.full_name}</span>
          </h1>
          <p className="text-sm text-zinc-400 mt-1">
            Master C programming through randomized 25-mark timed assessments and peer-contributed challenges.
          </p>
        </div>
        <Link
          to="/test"
          className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-sm font-semibold shadow-crimson transition-all"
        >
          <PlayCircle className="w-4 h-4" />
          {activeTest ? 'Resume Active Test' : 'Start 25-Mark Test'}
        </Link>
      </div>

      {activeTest && (
        <div className="p-4 rounded-2xl bg-rose-950/30 border border-rose-500/40 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-rose-400">
              Active Test Session #{activeTest.id}
            </div>
            <div className="text-sm text-zinc-200 mt-0.5">
              You have an in-progress timed assessment with{' '}
              <span className="font-semibold text-white">
                {Math.floor(activeTest.remaining_seconds / 60)}m {activeTest.remaining_seconds % 60}s
              </span>{' '}
              remaining.
            </div>
          </div>
          <Link
            to={`/test/${activeTest.id}`}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold shrink-0"
          >
            Continue Arena
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      )}

      {user?.role === 'admin' && stats?.pending_moderation_count > 0 && (
        <div className="p-4 rounded-2xl bg-amber-500/10 border border-amber-500/30 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <ShieldAlert className="w-5 h-5 text-amber-400 shrink-0" />
            <div className="text-sm text-zinc-200">
              <span className="font-semibold text-amber-300">{stats.pending_moderation_count}</span>{' '}
              submitted question(s) are awaiting moderation approval.
            </div>
          </div>
          <Link
            to="/admin"
            className="px-3.5 py-1.5 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 text-xs font-semibold"
          >
            Review Queue
          </Link>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        {cards.map((c) => {
          const Icon = c.icon
          return (
            <div
              key={c.label}
              className="p-5 rounded-2xl bg-[#111116] border border-[#242430] hover:border-[#343445] transition-colors"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-zinc-400">{c.label}</span>
                <div className={`p-2 rounded-lg border ${c.accent}`}>
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <div className="mt-3 text-2xl font-bold text-white">
                {loading ? '—' : c.value}
              </div>
            </div>
          )
        })}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="p-6 rounded-2xl bg-[#111116] border border-[#242430] flex flex-col justify-between">
          <div>
            <h2 className="text-base font-semibold text-white">Randomized 5-Question Test</h2>
            <p className="text-xs text-zinc-400 mt-1.5 leading-relaxed">
              5 unique published C questions drawn randomly from the shared pool. Test cases 1–5 are hidden
              and worth 1 mark each; test case 6 is visible for 0 marks.
            </p>
          </div>
          <Link
            to="/test"
            className="mt-5 inline-flex items-center gap-1.5 text-xs font-semibold text-rose-400 hover:text-rose-300"
          >
            Launch Test Arena <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="p-6 rounded-2xl bg-[#111116] border border-[#242430] flex flex-col justify-between">
          <div>
            <h2 className="text-base font-semibold text-white">Shared Question Pool</h2>
            <p className="text-xs text-zinc-400 mt-1.5 leading-relaxed">
              Explore curated C problems across Loops, Arrays, Strings, Pointers, and Functions. Practice with
              real GCC compilation in our isolated sandbox.
            </p>
          </div>
          <Link
            to="/pool"
            className="mt-5 inline-flex items-center gap-1.5 text-xs font-semibold text-rose-400 hover:text-rose-300"
          >
            Browse Pool <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="p-6 rounded-2xl bg-[#111116] border border-[#242430] flex flex-col justify-between">
          <div>
            <h2 className="text-base font-semibold text-white">Contribute a Problem</h2>
            <p className="text-xs text-zinc-400 mt-1.5 leading-relaxed">
              Author new C challenges with 6 test cases, validate your reference solution against all cases, and
              publish through moderation.
            </p>
          </div>
          <Link
            to="/contribute"
            className="mt-5 inline-flex items-center gap-1.5 text-xs font-semibold text-rose-400 hover:text-rose-300"
          >
            Upload Question <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>
    </div>
  )
}
