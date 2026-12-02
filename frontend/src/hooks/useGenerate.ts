import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { errorMessage } from '@/services/api'
import { jobApi } from '@/services/endpoints'
import { useToast } from '@/components/ui'
import { TASK_LABELS } from '@/utils/format'
import type { GenerateOptions, Job } from '@/types'

const isActive = (j: Job) => j.status === 'queued' || j.status === 'running'

export function useJobs(pid: string) {
  return useQuery({
    queryKey: ['p', pid, 'jobs'],
    queryFn: () => jobApi.list(pid),
    enabled: Boolean(pid),
    refetchInterval: (q) => (q.state.data?.some(isActive) ? 1500 : false),
  })
}

/** Starts an AI generation job and follows it to completion (survives navigation: it re-attaches to a running job). */
export function useGenerate(pid: string, task: string) {
  const qc = useQueryClient()
  const toast = useToast()
  const jobs = useJobs(pid)
  const [watchId, setWatchId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const active = jobs.data?.find((j) => j.task === task && isActive(j))

  const refreshAll = () => {
    qc.invalidateQueries({ queryKey: ['p', pid] })
    qc.invalidateQueries({ queryKey: ['project', pid] })
    qc.invalidateQueries({ queryKey: ['projects'] })
    qc.invalidateQueries({ queryKey: ['dashboard'] })
  }

  useEffect(() => { if (active && !watchId) setWatchId(active.id) }, [active, watchId])

  useEffect(() => {
    if (!watchId || !jobs.data) return
    const job = jobs.data.find((j) => j.id === watchId)
    if (!job || isActive(job)) return
    setWatchId(null)
    if (job.status === 'succeeded') {
      setError(null)
      toast.success(`${TASK_LABELS[task] ?? task} generated`)
    } else {
      setError(job.error ?? 'Generation failed')
      toast.error(job.error ?? 'Generation failed')
    }
    refreshAll()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [jobs.data, watchId])

  const start = useMutation({
    mutationFn: (options: GenerateOptions = {}) => jobApi.start(pid, task, options),
    onSuccess: (job) => { setError(null); setWatchId(job.id); qc.invalidateQueries({ queryKey: ['p', pid, 'jobs'] }) },
    onError: (e) => { const m = errorMessage(e); setError(m); toast.error(m) },
  })

  return { start: start.mutate, starting: start.isPending, running: Boolean(active) || start.isPending, job: active, error, clearError: () => setError(null) }
}
