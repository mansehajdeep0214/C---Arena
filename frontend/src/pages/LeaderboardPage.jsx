import React, { useEffect, useState } from 'react'
import { Trophy, Info } from 'lucide-react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'

export default function LeaderboardPage() {
  const { user } = useAuth()
  const [entries, setEntries] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .get('/leaderboard')
      .then((res) => setEntries(res.data))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
          <Trophy className="w-6 h-6 text-rose-500" />
          C-Arena Leaderboard
        </h1>
        <p className="text-sm text-zinc-400 mt-1">
          Top performers across completed 25-mark assessments.
        </p>
      </div>

      <div className="p-4 rounded-2xl bg-[#111116] border border-[#242430] flex items-start gap-3 text-xs text-zinc-300">
        <Info className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-white">Transparent Ranking Rules:</span> Each completed or
          timed-out test session is counted exactly once (practice runs and repeated edits within the same
          test never double-count). Ranked by Total Marks Earned (desc), then Average Score (desc), then
          fewer Tests Attempted.
        </div>
      </div>

      <div className="bg-[#111116] border border-[#242430] rounded-2xl overflow-hidden">
        {loading ? (
          <div className="py-12 text-center text-sm text-zinc-500">Loading leaderboard...</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#16161e] border-b border-[#242430] text-xs uppercase tracking-wider text-zinc-400">
                <tr>
                  <th className="px-5 py-3.5">Rank</th>
                  <th className="px-4 py-3.5">Username</th>
                  <th className="px-4 py-3.5">Total Marks Earned</th>
                  <th className="px-4 py-3.5">Tests Attempted</th>
                  <th className="px-4 py-3.5">Average Score</th>
                  <th className="px-5 py-3.5">Questions Contributed</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1f1f2a]">
                {entries.map((row) => {
                  const isMe = row.user_id === user?.id
                  return (
                    <tr
                      key={row.user_id}
                      className={isMe ? 'bg-rose-500/10' : 'hover:bg-[#15151d] transition-colors'}
                    >
                      <td className="px-5 py-3.5 font-mono font-bold text-white">
                        {row.rank <= 3 ? (
                          <span
                            className={`inline-flex items-center justify-center w-6 h-6 rounded-full text-xs ${
                              row.rank === 1
                                ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                                : row.rank === 2
                                ? 'bg-zinc-300/20 text-zinc-200 border border-zinc-400/40'
                                : 'bg-orange-500/20 text-orange-300 border border-orange-500/40'
                            }`}
                          >
                            {row.rank}
                          </span>
                        ) : (
                          `#${row.rank}`
                        )}
                      </td>
                      <td className="px-4 py-3.5">
                        <span className="font-semibold text-white">{row.username}</span>
                        {isMe && (
                          <span className="ml-2 text-[10px] font-semibold uppercase px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-300">
                            You
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3.5 font-mono font-bold text-rose-400">
                        {row.total_marks_earned}
                      </td>
                      <td className="px-4 py-3.5 font-mono text-zinc-300">{row.tests_attempted}</td>
                      <td className="px-4 py-3.5 font-mono text-zinc-300">
                        {row.average_score} / 25
                      </td>
                      <td className="px-5 py-3.5 font-mono text-zinc-300">
                        {row.questions_contributed}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
