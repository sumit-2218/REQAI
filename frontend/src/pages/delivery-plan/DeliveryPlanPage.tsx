import { useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { AlertTriangle, ArrowRight, BarChart3, CheckCircle2, Clock3, Coins, Layers3, ShieldAlert, Sparkles, UsersRound } from 'lucide-react'
import { Badge, Banner, Button, Card, ErrorState, Input, PageHeader, Select, Spinner, Textarea } from '@/components/ui'
import { useGenerate } from '@/hooks/useGenerate'
import { useProjectId } from '@/hooks/useProject'
import { artifactApi } from '@/services/endpoints'
import { errorMessage } from '@/services/api'
import type { DeliveryPlan, PlanningInput } from '@/types'

const DEFAULT_INPUT: PlanningInput = {
  currency: 'INR', total_budget: 300000, timeline_weeks: 12, team_size: 2, hourly_rate: 1000,
  expected_users: 'Up to 5,000 users in the first year', delivery_stage: 'MVP', platforms: ['Web application'],
  must_have_features: [], later_features: [], integrations: [], compliance_needs: [], notes: '',
}

const list = (value: string) => value.split(/[\n,]/).map((item) => item.trim()).filter(Boolean)
const joined = (value: string[]) => value.join(', ')
const money = (value: number, currency: string) => new Intl.NumberFormat(undefined, { style: 'currency', currency, maximumFractionDigits: 0 }).format(value || 0)

function Metric({ icon: Icon, label, value, detail }: { icon: typeof Coins; label: string; value: string; detail: string }) {
  return <Card className="planner-metric p-4"><div className="flex items-start gap-3"><div className="rounded-xl bg-brand-50 p-2 text-brand-700"><Icon className="h-5 w-5" /></div><div><p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p><p className="mt-1 text-lg font-semibold text-slate-900">{value}</p><p className="mt-1 text-xs text-slate-500">{detail}</p></div></div></Card>
}

export function DeliveryPlanPage() {
  const pid = useProjectId()
  const planQuery = useQuery({ queryKey: ['p', pid, 'artifact', 'delivery_plan'], queryFn: () => artifactApi.get<DeliveryPlan>(pid, 'delivery_plan') })
  const [input, setInput] = useState<PlanningInput>(DEFAULT_INPUT)
  const generate = useGenerate(pid, 'delivery_plan')
  const plan = planQuery.data?.data

  useEffect(() => { if (plan?.inputs) setInput(plan.inputs) }, [plan])
  const set = <K extends keyof PlanningInput>(key: K, value: PlanningInput[K]) => setInput((current) => ({ ...current, [key]: value }))
  const start = () => generate.start({ planning_input: input })

  if (planQuery.isLoading) return <Spinner label="Loading delivery plan…" />
  if (planQuery.isError) return <ErrorState message={errorMessage(planQuery.error)} onRetry={() => planQuery.refetch()} />

  return (
    <div className="space-y-6">
      <PageHeader title="Budget & timeline planner" description="Turn your approved requirements into a realistic delivery scope, cost range, team plan and architecture recommendation." />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,0.85fr)_minmax(0,1.35fr)]">
        <Card className="h-fit overflow-hidden">
          <div className="border-b border-slate-100 bg-slate-50/70 px-5 py-4"><h2 className="font-semibold text-slate-900">Project constraints</h2><p className="mt-1 text-sm text-slate-500">These values guide the AI. You can regenerate after changing them.</p></div>
          <div className="grid gap-4 p-5 sm:grid-cols-2 xl:grid-cols-1">
            <label className="block"><span className="mb-1 block text-sm font-medium text-slate-700">Budget</span><div className="flex gap-2"><Select className="w-24" value={input.currency} onChange={(e) => set('currency', e.target.value)}><option>INR</option><option>USD</option><option>EUR</option><option>GBP</option></Select><Input type="number" min="0" value={input.total_budget} onChange={(e) => set('total_budget', Number(e.target.value))} /></div></label>
            <label className="block"><span className="mb-1 block text-sm font-medium text-slate-700">Target delivery</span><div className="relative"><Input type="number" min="1" value={input.timeline_weeks} onChange={(e) => set('timeline_weeks', Number(e.target.value))} /><span className="absolute right-3 top-2 text-sm text-slate-400">weeks</span></div></label>
            <label className="block"><span className="mb-1 block text-sm font-medium text-slate-700">Team size</span><Input type="number" min="1" value={input.team_size} onChange={(e) => set('team_size', Number(e.target.value))} /></label>
            <label className="block"><span className="mb-1 block text-sm font-medium text-slate-700">Developer rate / hour</span><Input type="number" min="0" value={input.hourly_rate} onChange={(e) => set('hourly_rate', Number(e.target.value))} /></label>
            <label className="block sm:col-span-2 xl:col-span-1"><span className="mb-1 block text-sm font-medium text-slate-700">Delivery stage</span><Select value={input.delivery_stage} onChange={(e) => set('delivery_stage', e.target.value)}><option>MVP</option><option>Production release</option><option>Enterprise platform</option></Select></label>
            <label className="block sm:col-span-2 xl:col-span-1"><span className="mb-1 block text-sm font-medium text-slate-700">Expected users</span><Input value={input.expected_users} onChange={(e) => set('expected_users', e.target.value)} placeholder="e.g. 5,000 in year one" /></label>
            <label className="block sm:col-span-2 xl:col-span-1"><span className="mb-1 block text-sm font-medium text-slate-700">Platforms</span><Input value={joined(input.platforms)} onChange={(e) => set('platforms', list(e.target.value))} placeholder="Web application, iOS" /></label>
            <label className="block sm:col-span-2 xl:col-span-1"><span className="mb-1 block text-sm font-medium text-slate-700">Must-have features</span><Textarea rows={2} value={joined(input.must_have_features)} onChange={(e) => set('must_have_features', list(e.target.value))} placeholder="Login, payments, booking" /></label>
            <label className="block sm:col-span-2 xl:col-span-1"><span className="mb-1 block text-sm font-medium text-slate-700">Can wait until later</span><Textarea rows={2} value={joined(input.later_features)} onChange={(e) => set('later_features', list(e.target.value))} placeholder="Mobile apps, advanced reporting" /></label>
            <label className="block sm:col-span-2 xl:col-span-1"><span className="mb-1 block text-sm font-medium text-slate-700">Integrations or compliance</span><Textarea rows={2} value={joined([...input.integrations, ...input.compliance_needs])} onChange={(e) => set('integrations', list(e.target.value))} placeholder="Payment gateway, email, healthcare privacy" /></label>
            <label className="block sm:col-span-2 xl:col-span-1"><span className="mb-1 block text-sm font-medium text-slate-700">Notes</span><Textarea rows={2} value={input.notes} onChange={(e) => set('notes', e.target.value)} placeholder="Any constraints the plan should consider" /></label>
            <div className="sm:col-span-2 xl:col-span-1"><Button className="w-full" loading={generate.running} onClick={start}><Sparkles className="h-4 w-4" /> {plan ? 'Regenerate plan' : 'Create delivery plan'}</Button>{generate.running && <p className="mt-2 text-xs text-slate-500">Analysing requirements, cost and delivery constraints…</p>}{generate.error && <div className="mt-3"><Banner tone="red">{generate.error}</Banner></div>}</div>
          </div>
        </Card>

        {!plan ? <Card className="flex min-h-[430px] flex-col items-center justify-center px-8 text-center"><div className="rounded-2xl bg-brand-50 p-4 text-brand-700"><BarChart3 className="h-10 w-10" /></div><h2 className="mt-5 text-xl font-semibold">Plan before you build</h2><p className="mt-2 max-w-md text-sm leading-6 text-slate-600">Enter your budget, deadline and scope constraints. REQAI will propose an MVP, delivery phases, cost range and a practical architecture.</p></Card> : <PlanResult plan={plan} />}
      </div>
    </div>
  )
}

function PlanResult({ plan }: { plan: DeliveryPlan }) {
  const c = plan.inputs.currency || 'INR'
  const feasibilityTone = plan.feasibility.toLowerCase().includes('high') ? 'green' : plan.feasibility.toLowerCase().includes('low') ? 'red' : 'amber'
  return <div className="space-y-5">
    <Card className="overflow-hidden"><div className="planner-hero px-6 py-6 text-white"><div className="flex flex-wrap items-start justify-between gap-3"><div><div className="flex items-center gap-2"><Badge tone={feasibilityTone}>{plan.feasibility} feasibility</Badge><span className="text-sm text-indigo-100">AI delivery assessment</span></div><h2 className="mt-3 text-2xl font-semibold">{plan.architecture_recommendation}</h2><p className="mt-2 max-w-2xl text-sm leading-6 text-indigo-100">{plan.executive_summary}</p></div><Layers3 className="h-9 w-9 text-indigo-200" /></div></div><div className="grid gap-4 p-5 md:grid-cols-3"><Metric icon={Coins} label="Build estimate" value={`${money(plan.budget.estimated_low, c)}–${money(plan.budget.estimated_high, c)}`} detail={`Budget: ${money(plan.budget.stated_budget, c)}`} /><Metric icon={Clock3} label="Delivery window" value={`${plan.timeline.estimated_low_weeks}–${plan.timeline.estimated_high_weeks} weeks`} detail={`Target: ${plan.timeline.target_weeks} weeks · buffer: ${plan.timeline.buffer_weeks}`} /><Metric icon={BarChart3} label="Monthly running cost" value={`${money(plan.budget.monthly_running_low, c)}–${money(plan.budget.monthly_running_high, c)}`} detail={plan.timeline.on_track ? 'Timeline is currently on track' : 'Scope or capacity needs adjustment'} /></div></Card>
    <Card className="p-5"><div className="flex gap-3"><div className="rounded-xl bg-sky-50 p-2 text-sky-700"><Layers3 className="h-5 w-5" /></div><div><h3 className="font-semibold text-slate-900">Architecture recommendation</h3><p className="mt-1 text-sm leading-6 text-slate-600">{plan.architecture_reason}</p><p className="mt-3 text-sm font-medium text-slate-800">{plan.delivery_strategy}</p></div></div></Card>
    <Card className="p-5"><h3 className="mb-4 font-semibold text-slate-900">Feature scope</h3><div className="overflow-x-auto"><table className="w-full min-w-[560px] text-left text-sm"><thead className="border-b border-slate-100 text-xs uppercase tracking-wide text-slate-500"><tr><th className="pb-2 pr-3">Feature</th><th className="pb-2 pr-3">Phase</th><th className="pb-2 pr-3">Effort</th><th className="pb-2">Why</th></tr></thead><tbody className="divide-y divide-slate-100">{plan.features.map((feature, index) => <tr key={`${feature.feature}-${index}`}><td className="py-3 pr-3 font-medium text-slate-800">{feature.feature}<div className="text-xs font-normal text-slate-400">{feature.requirement_ids.join(', ')}</div></td><td className="py-3 pr-3"><Badge tone={feature.phase === 'MVP' ? 'green' : feature.phase === 'Phase 2' ? 'brand' : 'slate'}>{feature.phase}</Badge></td><td className="py-3 pr-3 text-slate-600">{feature.effort_hours} h</td><td className="py-3 text-slate-600">{feature.rationale}</td></tr>)}</tbody></table></div></Card>
    <div className="grid gap-5 lg:grid-cols-2"><Card className="p-5"><h3 className="mb-4 flex items-center gap-2 font-semibold text-slate-900"><Clock3 className="h-4 w-4 text-brand-600" /> Delivery milestones</h3><ol className="space-y-4">{plan.milestones.map((m, index) => <li key={`${m.name}-${index}`} className="flex gap-3"><span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-50 text-xs font-bold text-brand-700">{index + 1}</span><div><p className="text-sm font-medium text-slate-800">{m.name} <span className="font-normal text-slate-400">· {m.duration_weeks} week{m.duration_weeks === 1 ? '' : 's'}</span></p><p className="mt-0.5 text-sm text-slate-500">{m.outcome}</p></div></li>)}</ol></Card><Card className="p-5"><h3 className="mb-4 flex items-center gap-2 font-semibold text-slate-900"><UsersRound className="h-4 w-4 text-brand-600" /> Recommended team</h3><div className="space-y-3">{plan.team.map((member, index) => <div key={`${member.role}-${index}`} className="rounded-lg bg-slate-50 p-3"><p className="text-sm font-medium text-slate-800">{member.role} <span className="font-normal text-slate-400">· {member.allocation}</span></p><p className="mt-1 text-sm text-slate-500">{member.reason}</p></div>)}</div></Card></div>
    <div className="grid gap-5 lg:grid-cols-2"><Card className="p-5"><h3 className="mb-3 flex items-center gap-2 font-semibold text-slate-900"><ShieldAlert className="h-4 w-4 text-amber-600" /> Risks to manage</h3><div className="space-y-3">{plan.risks.map((risk, index) => <div key={`${risk.risk}-${index}`}><div className="flex items-center gap-2"><p className="text-sm font-medium text-slate-800">{risk.risk}</p><Badge tone={risk.impact === 'High' ? 'red' : risk.impact === 'Low' ? 'slate' : 'amber'}>{risk.impact}</Badge></div><p className="mt-1 text-sm text-slate-500">{risk.mitigation}</p></div>)}</div></Card><Card className="p-5"><h3 className="mb-3 flex items-center gap-2 font-semibold text-slate-900"><CheckCircle2 className="h-4 w-4 text-emerald-600" /> Suggested next steps</h3><ul className="space-y-2">{plan.next_steps.map((step, index) => <li key={`${step}-${index}`} className="flex gap-2 text-sm text-slate-600"><ArrowRight className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />{step}</li>)}</ul>{plan.build_vs_buy.length > 0 && <><h4 className="mt-5 text-sm font-semibold text-slate-800">Build or buy</h4><ul className="mt-2 space-y-1 text-sm text-slate-600">{plan.build_vs_buy.map((item, index) => <li key={index}>• {item}</li>)}</ul></>}</Card></div>
  </div>
}
