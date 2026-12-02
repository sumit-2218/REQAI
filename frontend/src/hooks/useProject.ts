import { useQuery } from '@tanstack/react-query'
import { useParams } from 'react-router-dom'
import { projectApi } from '@/services/endpoints'

export function useProjectId(): string {
  const { projectId } = useParams()
  return projectId ?? ''
}

export function useProject() {
  const id = useProjectId()
  return useQuery({ queryKey: ['project', id], queryFn: () => projectApi.get(id), enabled: Boolean(id) })
}
