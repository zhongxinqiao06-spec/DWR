import request from '@/config/axios'
import { useAuthStoreWithOut } from '@/store/modules/auth'
import { createDealCrudApi } from './shared'

export const dealWorkbenchApi = createDealCrudApi('/deal/workbench')

export const getWorkbenchSummaryApi = (projectId: number): Promise<IResponse> => {
  return request.get({ url: `/deal/workbench/projects/${projectId}/summary` })
}

export const runVendorAssessmentApi = (projectId: number, data: any = {}): Promise<IResponse> => {
  return request.post({ url: `/deal/workbench/projects/${projectId}/vendor-assessment/run`, data })
}

export const runPressureTestApi = (projectId: number, data: any = {}): Promise<IResponse> => {
  return request.post({ url: `/deal/workbench/projects/${projectId}/pressure-tests/run`, data })
}

export interface VendorScriptCandidate {
  id: string
  title: string
  tone: string
  style_prompt: string
  content: string
  tags: string[]
  must_not_commit: string[]
  fit_reason: string
  risk_note: string
}

export interface VendorScriptLibrary {
  library_id: string
  generated_by: string
  candidates: VendorScriptCandidate[]
  context_summary: Record<string, any>
}

export const generateVendorScriptLibraryApi = (
  projectId: number,
  data: any = {}
): Promise<IResponse<VendorScriptLibrary>> => {
  return request.post({ url: `/deal/workbench/projects/${projectId}/script-library/generate`, data })
}

export const addInterventionApi = (projectId: number, data: any): Promise<IResponse> => {
  return request.post({ url: `/deal/workbench/projects/${projectId}/interventions`, data })
}

export const addRoundApi = (projectId: number, data: any): Promise<IResponse> => {
  return request.post({ url: `/deal/workbench/projects/${projectId}/rounds`, data })
}

export const generateDecisionReportApi = (
  projectId: number,
  data: any = {}
): Promise<IResponse> => {
  return request.post({
    url: `/deal/workbench/projects/${projectId}/decision-reports/generate`,
    data
  })
}

export const listWorkbenchArchivesApi = (projectId: number): Promise<IResponse> => {
  return request.get({ url: `/deal/workbench/projects/${projectId}/archives` })
}

export const saveWorkbenchArchiveApi = (projectId: number, data: any = {}): Promise<IResponse> => {
  return request.post({ url: `/deal/workbench/projects/${projectId}/archives`, data })
}

export const loadWorkbenchArchiveApi = (
  projectId: number,
  archiveId: number
): Promise<IResponse> => {
  return request.post({ url: `/deal/workbench/projects/${projectId}/archives/${archiveId}/load` })
}

export const resetWorkbenchNegotiationApi = (projectId: number): Promise<IResponse> => {
  return request.post({ url: `/deal/workbench/projects/${projectId}/reset` })
}

export type DealRuntimeEvent = Record<string, any>

const streamPathMap = {
  assessment: 'vendor-assessment/stream',
  pressure: 'pressure-tests/stream',
  report: 'decision-reports/stream'
}

export const streamWorkbenchRunApi = async (
  projectId: number,
  type: keyof typeof streamPathMap,
  data: any = {},
  onEvent: (event: DealRuntimeEvent) => void
) => {
  const authStore = useAuthStoreWithOut()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json'
  }
  if (authStore.getToken) {
    headers[authStore.getTokenKey || 'Authorization'] = authStore.getToken
  }
  const response = await fetch(`/api/deal/workbench/projects/${projectId}/${streamPathMap[type]}`, {
    method: 'POST',
    headers,
    body: JSON.stringify(data)
  })
  if (!response.ok || !response.body) {
    throw new Error(`Stream request failed: ${response.status}`)
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const frames = buffer.split('\n\n')
    buffer = frames.pop() || ''
    for (const frame of frames) {
      const line = frame.split('\n').find((item) => item.startsWith('data:'))
      if (!line) continue
      onEvent(JSON.parse(line.slice(5).trim()))
    }
  }
}
