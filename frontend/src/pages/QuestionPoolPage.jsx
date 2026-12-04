import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Search, Filter, Code2, User as UserIcon, ArrowRight } from 'lucide-react'
import api from '../services/api'

const DIFF_COLORS = {
  Easy: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  Medium: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  Hard: 'bg-rose-500/15 text-rose-400 border-rose-500/30',
}

export default function QuestionPoolPage() {
  const [questions, setQuestions] = useState([])
  const [topics, setTopics] = useState([])
  const [search, setSearch] = useState('')
  const [difficulty, setDifficulty] = useState('All')
  const [topic, setTopic] = useState('All')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get('/questions/topics').then((res) => setTopics(res.data)).catch(() => {})
  }, [])

  useEffect(() => {
    setLoading(true)
    const params = {}
    if (search.trim()) params.search = search.trim()
    if (difficulty !== 'All') params.difficulty = difficulty
    if (topic !== 'All') params.topic = topic

    api
      .get('/questions', { params })
      .then((res) => setQuestions(res.data))
      .finally(() => setLoading(false))
  }, [search, difficulty, topic])

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-white">Shared Question Pool</h1>
        <p className="text-sm text-zinc-400 mt-1">
          Published C programming problems contributed and verified by the community.
        </p>
      </div>

      <div className="flex flex-col md:flex-row gap-3 bg-[#111116] p-4 rounded-2xl border border-[#242430]">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-zinc-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search questions by title..."
            className="w-full pl-10 pr-4 py-2 bg-[#0a0a0e] border border-[#262633] focus:border-rose-500 rounded-xl text-sm text-white placeholder:text-zinc-600 outline-none"
          />
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <Filter className="w-4 h-4 text-zinc-500" />
            <select
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
              className="px-3 py-2 bg-[#0a0a0e] border border-[#262633] rounded-xl text-sm text-zinc-200 outline-none focus:border-rose-500"
            >
              <option value="All">All Difficulties</option>
              <option value="Easy">Easy</option>
              <option value="Medium">Medium</option>
              <option value="Hard">Hard</option>
            </select>
          </div>
          <select
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            className="px-3 py-2 bg-[#0a0a0e] border border-[#262633] rounded-xl text-sm text-zinc-200 outline-none focus:border-rose-500"
          >
            <option value="All">All Topics</option>
            {topics.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading ? (
        <div className="py-16 text-center text-sm text-zinc-500">Loading question pool...</div>
      ) : questions.length === 0 ? (
        <div className="py-16 text-center rounded-2xl bg-[#111116] border border-[#242430] text-sm text-zinc-400">
          No published questions match your filters.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {questions.map((q) => (
            <Link
              key={q.id}
              to={`/pool/${q.id}`}
              className="group p-5 rounded-2xl bg-[#111116] border border-[#242430] hover:border-rose-500/40 transition-all flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-3">
                  <span
                    className={`px-2.5 py-0.5 text-xs font-semibold rounded-md border ${
                      DIFF_COLORS[q.difficulty] || 'bg-zinc-800 text-zinc-300'
                    }`}
                  >
                    {q.difficulty}
                  </span>
                  <span className="px-2.5 py-0.5 text-xs font-medium rounded-md bg-[#1a1a24] text-zinc-300 border border-[#2a2a38]">
                    {q.topic}
                  </span>
                </div>
                <h3 className="text-base font-semibold text-white group-hover:text-rose-400 transition-colors">
                  {q.title}
                </h3>
              </div>

              <div className="mt-5 pt-3 border-t border-[#20202b] flex items-center justify-between text-xs text-zinc-500">
                <span className="inline-flex items-center gap-1.5">
                  <UserIcon className="w-3.5 h-3.5" />
                  {q.author_username}
                </span>
                <span className="inline-flex items-center gap-1 text-rose-400 font-semibold">
                  <Code2 className="w-3.5 h-3.5" />
                  Solve (5 Marks)
                  <ArrowRight className="w-3 h-3 group-hover:translate-x-0.5 transition-transform" />
                </span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
