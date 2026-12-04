import React, { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard,
  PlayCircle,
  Database,
  FilePlus2,
  FolderGit2,
  History,
  Trophy,
  User,
  ShieldAlert,
  LogOut,
  Menu,
  X,
} from 'lucide-react'
import Logo from '../components/Logo'
import { useAuth } from '../context/AuthContext'

export default function AppLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [mobileOpen, setMobileOpen] = useState(false)

  const navItems = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/test', label: 'Start Test', icon: PlayCircle },
    { to: '/pool', label: 'Question Pool', icon: Database },
    { to: '/contribute', label: 'Upload Question', icon: FilePlus2 },
    { to: '/contributions', label: 'My Contributions', icon: FolderGit2 },
    { to: '/history', label: 'Test History', icon: History },
    { to: '/leaderboard', label: 'Leaderboard', icon: Trophy },
    { to: '/profile', label: 'Profile', icon: User },
  ]

  if (user?.role === 'admin') {
    navItems.push({ to: '/admin', label: 'Moderation', icon: ShieldAlert })
  }

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const SidebarContent = () => (
    <div className="flex flex-col h-full">
      <div className="px-5 py-5 border-b border-[#22222d]">
        <Logo />
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-rose-600/15 text-rose-400 border border-rose-500/30 shadow-[0_0_16px_-6px_rgba(225,29,72,0.5)]'
                    : 'text-zinc-400 hover:text-zinc-100 hover:bg-[#171720] border border-transparent'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          )
        })}
      </nav>

      <div className="p-3 border-t border-[#22222d] space-y-2">
        <div className="px-3 py-2 rounded-xl bg-[#14141b] border border-[#242430]">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-white truncate">{user?.username}</span>
            <span className="text-[10px] font-semibold uppercase px-1.5 py-0.5 rounded bg-rose-500/15 text-rose-400 border border-rose-500/25">
              {user?.role}
            </span>
          </div>
          <div className="text-[11px] text-zinc-500 truncate mt-0.5">{user?.email}</div>
        </div>
        <button
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold text-zinc-300 hover:text-white bg-[#171720] hover:bg-rose-600/20 border border-[#272736] hover:border-rose-500/40 transition-colors"
        >
          <LogOut className="w-3.5 h-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  )

  return (
    <div className="min-h-screen bg-[#08080b] text-zinc-100 flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 bg-[#0d0d12] border-r border-[#22222d]">
        <SidebarContent />
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative w-64 max-w-full bg-[#0d0d12] border-r border-[#22222d] z-10">
            <button
              onClick={() => setMobileOpen(false)}
              className="absolute top-4 right-4 p-1.5 text-zinc-400 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>
            <SidebarContent />
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        <header className="lg:hidden sticky top-0 z-30 flex items-center justify-between px-4 py-3 bg-[#0d0d12]/95 backdrop-blur border-b border-[#22222d]">
          <Logo size={28} />
          <button
            onClick={() => setMobileOpen(true)}
            className="p-2 rounded-lg bg-[#16161e] border border-[#262633] text-zinc-300"
          >
            <Menu className="w-5 h-5" />
          </button>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
