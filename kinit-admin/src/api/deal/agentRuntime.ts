import request from '@/config/axios'
import { useAuthStoreWithOut } from '@/store/modules/auth'
import type { DealRuntimeEvent } from './workbench'

export const runAgentRuntimeApi = (data: any): Promise<IResponse> => {
  return request.post({ url: '/deal/agent-runtime/runs', data })
}

export const getAgentRunEventsApi = (runId: number): Promise<IResponse> => {
  return request.get({ url: `/deal/agent-runtime/runs/${runId}/events` })
}

export const testModelChatApi = (deploymentId: number, data: any): Promise<IResponse> => {
  return request.post({
    url: `/deal/agent-runtime/model-deployments/${deploymentId}/chat-test`,
    data
  })
}

export const streamAgentRuntimeApi = async (
  data: any,
  onEvent: (event: DealRuntimeEvent) => void
) => {
  const authStore = useAuthStoreWithOut()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json'
  }
  if (authStore.getToken) {
    headers[authStore.getTokenKey || 'Authorization'] = authStore.getToken
  }
  const response = await fetch('/api/deal/agent-runtime/runs/stream', {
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
    frames.forEach((frame) => {
      const line = frame.split('\n').find((item) => item.startsWith('data:'))
      if (line) onEvent(JSON.parse(line.slice(5).trim()))
    })
  }
}
