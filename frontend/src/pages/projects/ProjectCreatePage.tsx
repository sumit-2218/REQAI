import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ProjectForm } from '@/components/common/ProjectForm'
import { Banner, Card, PageHeader, useToast } from '@/components/ui'
import { errorMessage } from '@/services/api'
import { projectApi } from '@/services/endpoints'

export function ProjectCreatePage() {
  const nav = useNavigate()
  const qc = useQueryClient()
  const toast = useToast()
  const [error, setError] = useState('')
  return (
    <div className="mx-auto max-w-2xl">
      <PageHeader title="New project" description="Tell REQAI about your software idea. You can refine everything later." />
      <Card className="p-5">
        {error && <div className="mb-4"><Banner tone="red">{error}</Banner></div>}
        <ProjectForm submitLabel="Create project" onSubmit={async (v) => {
          setError('')
          try {
            const p = await projectApi.create(v)
            await qc.invalidateQueries({ queryKey: ['projects'] })
            await qc.invalidateQueries({ queryKey: ['dashboard'] })
            toast.success('Project created')
            nav(`/app/projects/${p.id}`)
          } catch (e) { setError(errorMessage(e)) }
        }} />
      </Card>
    </div>
  )
}
