import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { User, Mail, Shield, Calendar, LogOut, Lock, CheckCircle2, AlertCircle } from 'lucide-react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'

export default function ProfilePage() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [stats, setStats] = useState(null)

  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmNewPassword, setConfirmNewPassword] = useState('')
  const [pwLoading, setPwLoading] = useState(false)
  const [pwError, setPwError] = useState('')
  const [pwSuccess, setPwSuccess] = useState('')

  useEffect(() => {
    api.get('/auth/dashboard').then((res) => setStats(res.data)).catch(() => {})
  }, [])

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const handleChangePassword = async (e) => {
    e.preventDefault()
    setPwError('')
    setPwSuccess('')

    if (!currentPassword) {
      setPwError('Please enter your current password.')
      return
    }
    if (newPassword.length < 8) {
      setPwError('New password must be at least 8 characters long.')
      return
    }
    if (newPassword !== confirmNewPassword) {
      setPwError('New password and confirmation do not match.')
      return
    }
    if (newPassword === currentPassword) {
      setPwError('New password must be different from your current password.')
      return
    }

    setPwLoading(true)
    try {
      const { data } = await api.post('/auth/change-password', {
        current_password: currentPassword,
        new_password: newPassword,
        confirm_new_password: confirmNewPassword,
      })
      setPwSuccess(data.message || 'Password updated successfully.')
      setCurrentPassword('')
      setNewPassword('')
      setConfirmNewPassword('')
    } catch (err) {
      const detail = err.response?.data?.detail
      if (Array.isArray(detail)) {
        setPwError(detail.map((d) => d.msg).join(', '))
      } else {
        setPwError(detail || 'Failed to update password.')
      }
    } finally {
      setPwLoading(false)
    }
  }

  return (
    <div className="max-w-3xl space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-white">Profile &amp; Session</h1>
        <p className="text-sm text-zinc-400 mt-1">Manage your C-Arena identity, security, and lifetime metrics.</p>
      </div>

      <div className="bg-[#111116] border border-[#242430] rounded-2xl p-6 space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-5 border-b border-[#22222e]">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-rose-600/20 border border-rose-500/40 flex items-center justify-center text-xl font-extrabold text-rose-400">
              {user?.username?.slice(0, 2).toUpperCase()}
            </div>
            <div>
              <h2 className="text-lg font-bold text-white">{user?.full_name}</h2>
              <div className="text-sm text-zinc-400">@{user?.username}</div>
            </div>
          </div>

          <button
            onClick={handleLogout}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-rose-600/15 hover:bg-rose-600/25 border border-rose-500/30 text-xs font-semibold text-rose-300"
          >
            <LogOut className="w-4 h-4" />
            Logout Session
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
          <div className="p-3.5 rounded-xl bg-[#0a0a0e] border border-[#22222e] flex items-center gap-3">
            <Mail className="w-4 h-4 text-zinc-500" />
            <div>
              <div className="text-[11px] text-zinc-500">Email</div>
              <div className="text-zinc-200">{user?.email}</div>
            </div>
          </div>
          <div className="p-3.5 rounded-xl bg-[#0a0a0e] border border-[#22222e] flex items-center gap-3">
            <Shield className="w-4 h-4 text-rose-400" />
            <div>
              <div className="text-[11px] text-zinc-500">Role</div>
              <div className="text-zinc-200 uppercase font-semibold text-xs">{user?.role}</div>
            </div>
          </div>
          <div className="p-3.5 rounded-xl bg-[#0a0a0e] border border-[#22222e] flex items-center gap-3">
            <User className="w-4 h-4 text-zinc-500" />
            <div>
              <div className="text-[11px] text-zinc-500">Username</div>
              <div className="text-zinc-200">{user?.username}</div>
            </div>
          </div>
          <div className="p-3.5 rounded-xl bg-[#0a0a0e] border border-[#22222e] flex items-center gap-3">
            <Calendar className="w-4 h-4 text-zinc-500" />
            <div>
              <div className="text-[11px] text-zinc-500">Member Since</div>
              <div className="text-zinc-200">
                {user?.created_at ? new Date(user.created_at).toLocaleDateString() : '—'}
              </div>
            </div>
          </div>
        </div>

        {stats && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
            <div className="p-3.5 rounded-xl bg-[#0a0a0e] border border-[#22222e]">
              <div className="text-[11px] text-zinc-500">Tests Attempted</div>
              <div className="text-lg font-bold text-white mt-0.5">{stats.tests_attempted}</div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#0a0a0e] border border-[#22222e]">
              <div className="text-[11px] text-zinc-500">Total Marks</div>
              <div className="text-lg font-bold text-rose-400 mt-0.5">{stats.total_marks_earned}</div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#0a0a0e] border border-[#22222e]">
              <div className="text-[11px] text-zinc-500">Avg Score</div>
              <div className="text-lg font-bold text-white mt-0.5">{stats.average_score}/25</div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#0a0a0e] border border-[#22222e]">
              <div className="text-[11px] text-zinc-500">Contributed</div>
              <div className="text-lg font-bold text-white mt-0.5">{stats.questions_contributed}</div>
            </div>
          </div>
        )}
      </div>

      {/* Change Password Card */}
      <div className="bg-[#111116] border border-[#242430] rounded-2xl p-6 space-y-4">
        <div className="flex items-center gap-2.5 pb-3 border-b border-[#22222e]">
          <Lock className="w-4 h-4 text-rose-400" />
          <div>
            <h2 className="text-base font-semibold text-white">Change Password</h2>
            <p className="text-xs text-zinc-400">
              Update your account password. Other active sessions will be signed out automatically.
            </p>
          </div>
        </div>

        {pwError && (
          <div className="px-3.5 py-2.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{pwError}</span>
          </div>
        )}

        {pwSuccess && (
          <div className="px-3.5 py-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-300 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{pwSuccess}</span>
          </div>
        )}

        <form onSubmit={handleChangePassword} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1.5">
              Current Password
            </label>
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full px-3.5 py-2.5 bg-[#0a0a0e] border border-[#262633] focus:border-rose-500 rounded-xl text-sm text-white placeholder:text-zinc-600 outline-none transition-colors"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1.5">
                New Password (min 8 chars)
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-3.5 py-2.5 bg-[#0a0a0e] border border-[#262633] focus:border-rose-500 rounded-xl text-sm text-white placeholder:text-zinc-600 outline-none transition-colors"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1.5">
                Confirm New Password
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={confirmNewPassword}
                onChange={(e) => setConfirmNewPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-3.5 py-2.5 bg-[#0a0a0e] border border-[#262633] focus:border-rose-500 rounded-xl text-sm text-white placeholder:text-zinc-600 outline-none transition-colors"
              />
            </div>
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={pwLoading}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold shadow-crimson transition-colors disabled:opacity-50"
            >
              <Lock className="w-3.5 h-3.5" />
              {pwLoading ? 'Updating...' : 'Update Password'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
