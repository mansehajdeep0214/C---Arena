import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, Lock, Mail, User, AtSign } from 'lucide-react'
import Logo from '../components/Logo'
import { useAuth } from '../context/AuthContext'

export default function RegisterPage() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    full_name: '',
    username: '',
    email: '',
    password: '',
    confirm_password: '',
  })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleChange = (field) => (e) => {
    setForm((prev) => ({ ...prev, [field]: e.target.value }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')

    if (form.full_name.trim().length < 2) {
      setError('Full name must be at least 2 characters.')
      return
    }
    if (!/^[a-zA-Z0-9_.-]{3,50}$/.test(form.username.trim())) {
      setError('Username must be 3-50 characters (letters, numbers, _, ., -).')
      return
    }
    if (!form.email.includes('@')) {
      setError('Please provide a valid email address.')
      return
    }
    if (form.password.length < 8) {
      setError('Password must be at least 8 characters long.')
      return
    }
    if (form.password !== form.confirm_password) {
      setError('Password and Confirm Password do not match.')
      return
    }

    setLoading(true)
    try {
      await register({
        ...form,
        full_name: form.full_name.trim(),
        username: form.username.trim(),
        email: form.email.trim(),
      })
      navigate('/dashboard')
    } catch (err) {
      const detail = err.response?.data?.detail
      if (Array.isArray(detail)) {
        setError(detail.map((d) => d.msg).join(', '))
      } else {
        setError(detail || 'Registration failed.')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#08080b] arena-grid-bg flex items-center justify-center p-4">
      <div className="w-full max-w-md space-y-6 animate-fade-in">
        <div className="flex flex-col items-center text-center">
          <Logo size={42} />
          <h1 className="mt-5 text-2xl font-bold tracking-tight text-white">
            Create Your Account
          </h1>
          <p className="mt-1 text-sm text-zinc-400">
            Join the collaborative C programming assessment platform.
          </p>
        </div>

        <div className="bg-[#111116] border border-[#262633] rounded-2xl p-6 sm:p-7 shadow-2xl">
          {error && (
            <div className="mb-4 px-3.5 py-2.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3.5">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Full Name
              </label>
              <div className="relative">
                <User className="w-4 h-4 text-zinc-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  required
                  value={form.full_name}
                  onChange={handleChange('full_name')}
                  placeholder="Ada Lovelace"
                  className="w-full pl-10 pr-3.5 py-2.5 bg-[#0a0a0e] border border-[#262633] focus:border-rose-500 rounded-xl text-sm text-white placeholder:text-zinc-600 outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Username
              </label>
              <div className="relative">
                <AtSign className="w-4 h-4 text-zinc-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  required
                  value={form.username}
                  onChange={handleChange('username')}
                  placeholder="ada_c99"
                  className="w-full pl-10 pr-3.5 py-2.5 bg-[#0a0a0e] border border-[#262633] focus:border-rose-500 rounded-xl text-sm text-white placeholder:text-zinc-600 outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-zinc-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="email"
                  required
                  value={form.email}
                  onChange={handleChange('email')}
                  placeholder="ada@example.com"
                  className="w-full pl-10 pr-3.5 py-2.5 bg-[#0a0a0e] border border-[#262633] focus:border-rose-500 rounded-xl text-sm text-white placeholder:text-zinc-600 outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Password (min 8 chars)
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-zinc-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="password"
                  required
                  value={form.password}
                  onChange={handleChange('password')}
                  placeholder="••••••••"
                  className="w-full pl-10 pr-3.5 py-2.5 bg-[#0a0a0e] border border-[#262633] focus:border-rose-500 rounded-xl text-sm text-white placeholder:text-zinc-600 outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Confirm Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-zinc-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="password"
                  required
                  value={form.confirm_password}
                  onChange={handleChange('confirm_password')}
                  placeholder="••••••••"
                  className="w-full pl-10 pr-3.5 py-2.5 bg-[#0a0a0e] border border-[#262633] focus:border-rose-500 rounded-xl text-sm text-white placeholder:text-zinc-600 outline-none"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 py-2.5 px-4 mt-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-sm font-semibold shadow-crimson transition-all disabled:opacity-50"
            >
              <span>{loading ? 'Creating Account...' : 'Register & Enter Arena'}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>
        </div>

        <p className="text-center text-sm text-zinc-400">
          Already have an account?{' '}
          <Link to="/login" className="text-rose-400 hover:text-rose-300 font-semibold">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  )
}
