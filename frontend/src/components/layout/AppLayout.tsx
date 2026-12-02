import { LayoutDashboard, LifeBuoy, LogOut, PlusCircle, ShieldCheck, UserCircle } from 'lucide-react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { Logo } from './Logo'
import { useAuth } from '@/context/AuthContext'
import { cn } from '@/utils/format'

export function AppLayout() {
  const { user, logout } = useAuth()
  const nav = useNavigate()
  const items = [
    { to: '/app/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/app/projects/new', label: 'New project', icon: PlusCircle },
    { to: '/app/support', label: 'Support', icon: LifeBuoy },
    { to: '/app/profile', label: 'Profile', icon: UserCircle },
    ...(user?.role === 'admin' ? [{ to: '/app/admin', label: 'Admin', icon: ShieldCheck }] : []),
  ]
  const doLogout = async () => { await logout(); nav('/login') }

  return (
    <div className="min-h-screen md:flex">
      <aside className="hidden w-60 shrink-0 flex-col border-r border-slate-200 bg-white md:flex">
        <div className="px-5 py-5"><Logo /></div>
        <nav className="flex-1 space-y-1 px-3" aria-label="Main">
          {items.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={({ isActive }) => cn('flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium', isActive ? 'bg-brand-50 text-brand-700' : 'text-slate-600 hover:bg-slate-100')}>
              <Icon className="h-5 w-5" aria-hidden /> {label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-slate-200 p-4">
          <p className="truncate text-sm font-medium text-slate-800">{user?.name}</p>
          <p className="truncate text-xs text-slate-500">{user?.email}</p>
          <button onClick={doLogout} className="mt-3 flex items-center gap-2 text-sm text-slate-500 hover:text-slate-800"><LogOut className="h-4 w-4" /> Sign out</button>
        </div>
      </aside>

      <div className="min-w-0 flex-1 pb-20 md:pb-0">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 md:hidden">
          <Logo />
          <button onClick={doLogout} aria-label="Sign out" className="rounded p-2 text-slate-500 hover:bg-slate-100"><LogOut className="h-5 w-5" /></button>
        </header>
        <main className="mx-auto max-w-6xl p-4 sm:p-6"><Outlet /></main>
      </div>

      <nav aria-label="Mobile" className="fixed inset-x-0 bottom-0 z-40 flex border-t border-slate-200 bg-white md:hidden">
        {items.map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to} className={({ isActive }) => cn('flex flex-1 flex-col items-center gap-0.5 py-2 text-[11px] font-medium', isActive ? 'text-brand-700' : 'text-slate-500')}>
            <Icon className="h-5 w-5" aria-hidden /> {label.replace('New project', 'New')}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
