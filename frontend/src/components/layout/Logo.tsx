import { Link } from 'react-router-dom'

export function Logo({ to = '/app/dashboard' }: { to?: string }) {
  return (
    <Link to={to} className="flex items-center gap-2 text-lg font-bold text-slate-900">
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-sm text-white">R</span>
      REQ<span className="text-brand-600">AI</span>
    </Link>
  )
}
