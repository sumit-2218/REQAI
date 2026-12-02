import { ArrowRight, BarChart3, Boxes, CheckCircle2, ClipboardCheck, Cpu, FileText, GitBranch, ShieldCheck, Sparkles, TimerReset } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Logo } from '@/components/layout/Logo'
import { Button } from '@/components/ui'
import { useAuth } from '@/context/AuthContext'

const FEATURES = [
  { icon: ClipboardCheck, title: 'Requirements that are testable', text: 'Functional and non-functional requirements with actors, priorities and acceptance criteria, plus ambiguities and conflicts found for you.' },
  { icon: Boxes, title: 'Architecture, data and APIs', text: 'Technology recommendations, system architecture, database schema with ER diagrams, and OpenAPI-compatible API design.' },
  { icon: GitBranch, title: 'Behavior and traceability', text: 'State-machine behavior models and a live Requirement → Behavior → API → Database → Test traceability matrix with change impact.' },
  { icon: FileText, title: 'Professional documents', text: 'Generate an SRS and technical documents and export to PDF, DOCX, Markdown and JSON.' },
  { icon: BarChart3, title: 'Plan cost and timeline', text: 'Turn approved requirements into an MVP scope, budget range, delivery milestones, team recommendation and architecture fit.' },
  { icon: Cpu, title: 'Runs on your machine', text: 'A local Qwen model does the work. Your project ideas never leave your computer.' },
  { icon: ShieldCheck, title: 'Validated, versioned output', text: 'Every AI result is schema-validated before it is saved, and every change is versioned so you can compare and restore.' },
]

export function LandingPage() {
  const { user } = useAuth()
  return (
    <div className="landing-shell min-h-screen overflow-hidden text-slate-900">
      <header className="relative z-10 mx-auto flex max-w-7xl items-center justify-between px-5 py-5 lg:px-8"><Logo to="/" />
        <div className="flex items-center gap-2">{user ? <Link to="/app/dashboard"><Button>Open dashboard</Button></Link> : <><Link to="/login"><Button variant="ghost" className="hidden sm:inline-flex">Sign in</Button></Link><Link to="/register"><Button>Get started <ArrowRight className="h-4 w-4" /></Button></Link></>}</div>
      </header>
      <main>
        <section className="relative mx-auto max-w-7xl px-5 pb-20 pt-14 lg:px-8 lg:pb-28 lg:pt-20">
          <div className="landing-orb landing-orb-one" /><div className="landing-orb landing-orb-two" />
          <div className="relative grid items-center gap-12 lg:grid-cols-[1.06fr_0.94fr]">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-brand-100 bg-white/80 px-3 py-1.5 text-xs font-semibold text-brand-700 shadow-sm"><Sparkles className="h-3.5 w-3.5" /> Local AI for better software decisions</div>
              <h1 className="mt-6 max-w-3xl text-5xl font-semibold leading-[1.03] tracking-[-0.045em] text-slate-950 sm:text-6xl">Move from a product idea to a <span className="text-gradient">build-ready plan.</span></h1>
              <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-600">REQAI gives every software idea a clear path: validated requirements, practical architecture, delivery cost, timeline, tests, and exportable documentation.</p>
              <div className="mt-8 flex flex-wrap gap-3"><Link to={user ? '/app/projects/new' : '/register'}><Button size="md">Create a project <ArrowRight className="h-4 w-4" /></Button></Link><a href="#workflow"><Button variant="secondary" size="md">Explore the workflow</Button></a></div>
              <div className="mt-9 flex flex-wrap gap-x-6 gap-y-3 text-sm text-slate-600"><span className="inline-flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-600" /> Local and private</span><span className="inline-flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-600" /> Structured AI output</span><span className="inline-flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-600" /> Versioned decisions</span></div>
            </div>
            <div className="landing-preview rounded-3xl border border-white/70 bg-white/75 p-4 shadow-2xl shadow-indigo-950/10 backdrop-blur sm:p-5">
              <div className="flex items-center justify-between border-b border-slate-100 px-2 pb-4"><div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-rose-400" /><span className="h-2.5 w-2.5 rounded-full bg-amber-400" /><span className="h-2.5 w-2.5 rounded-full bg-emerald-400" /></div><span className="text-xs font-medium text-slate-400">Delivery intelligence</span></div>
              <div className="grid gap-3 p-2 pt-5 sm:grid-cols-2"><div className="rounded-2xl bg-slate-950 p-5 text-white sm:col-span-2"><div className="flex items-start justify-between"><div><p className="text-xs font-medium uppercase tracking-[0.16em] text-indigo-200">Recommended approach</p><p className="mt-2 text-xl font-semibold">Modular monolith</p></div><Boxes className="h-6 w-6 text-indigo-300" /></div><p className="mt-3 text-sm leading-6 text-slate-300">Ship the core experience quickly, keep modules clear, and split services only when scale demands it.</p></div><div className="rounded-2xl bg-brand-50 p-4"><TimerReset className="h-5 w-5 text-brand-600" /><p className="mt-5 text-xs font-medium uppercase tracking-wide text-slate-500">Delivery range</p><p className="mt-1 text-xl font-semibold text-slate-900">10–14 weeks</p></div><div className="rounded-2xl bg-emerald-50 p-4"><BarChart3 className="h-5 w-5 text-emerald-600" /><p className="mt-5 text-xs font-medium uppercase tracking-wide text-slate-500">MVP scope</p><p className="mt-1 text-xl font-semibold text-slate-900">On budget</p></div></div>
            </div>
          </div>
        </section>
        <section id="workflow" className="border-y border-slate-200/80 bg-white/70"><div className="mx-auto max-w-7xl px-5 py-16 lg:px-8"><div className="max-w-2xl"><p className="text-sm font-semibold text-brand-700">ONE CONNECTED WORKFLOW</p><h2 className="mt-3 text-3xl font-semibold tracking-tight text-slate-950">Make the important decisions before development starts.</h2></div><div className="mt-10 grid gap-4 md:grid-cols-3"><div className="workflow-step"><span>01</span><ClipboardCheck className="h-6 w-6 text-brand-600" /><h3>Define the problem</h3><p>Generate and refine requirements until each one is specific, testable and approved.</p></div><div className="workflow-step"><span>02</span><BarChart3 className="h-6 w-6 text-brand-600" /><h3>Plan delivery</h3><p>Use your budget, deadline and team capacity to shape a realistic MVP and roadmap.</p></div><div className="workflow-step"><span>03</span><FileText className="h-6 w-6 text-brand-600" /><h3>Build with clarity</h3><p>Generate architecture, APIs, tests, traceability and professional documentation.</p></div></div></div></section>
        <section className="mx-auto max-w-7xl px-5 py-20 lg:px-8"><div className="mb-10 flex flex-wrap items-end justify-between gap-5"><div><p className="text-sm font-semibold text-brand-700">COMPLETE REQUIREMENTS WORKBENCH</p><h2 className="mt-3 text-3xl font-semibold tracking-tight text-slate-950">Everything your software idea needs to become actionable.</h2></div><Link to={user ? '/app/dashboard' : '/register'} className="text-sm font-semibold text-brand-700 hover:text-brand-900">Start planning <ArrowRight className="ml-1 inline h-4 w-4" /></Link></div><div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{FEATURES.map(({ icon: Icon, title, text }) => <div key={title} className="landing-feature rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"><div className="inline-flex rounded-xl bg-brand-50 p-2.5 text-brand-700"><Icon className="h-5 w-5" /></div><h3 className="mt-5 font-semibold text-slate-900">{title}</h3><p className="mt-2 text-sm leading-6 text-slate-600">{text}</p></div>)}</div></section>
        <section className="mx-auto max-w-7xl px-5 pb-20 lg:px-8"><div className="rounded-3xl bg-slate-950 px-7 py-12 text-center text-white sm:px-12"><p className="text-sm font-semibold text-indigo-300">READY WHEN YOU ARE</p><h2 className="mx-auto mt-3 max-w-2xl text-3xl font-semibold tracking-tight">Start with the idea. Leave with a plan your team can build.</h2><p className="mx-auto mt-4 max-w-xl text-sm leading-6 text-slate-300">All generation stays on your machine with your local model.</p><div className="mt-7"><Link to={user ? '/app/projects/new' : '/register'}><Button className="bg-white text-slate-950 hover:bg-indigo-50">Create your first project <ArrowRight className="h-4 w-4" /></Button></Link></div></div></section>
      </main>
    </div>
  )
}
