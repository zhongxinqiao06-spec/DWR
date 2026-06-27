import request from '@/config/axios'
import { createDealCrudApi } from './shared'

export const dealAgentConfigApi = createDealCrudApi('/deal/agent-config')

export const getDealWorkflowOptionsApi = (): Promise<IResponse> => {
  return request.get({ url: '/deal/agent-config/workflow-options' })
}

export const bindAgentRuntimeProfileApi = (
  agentType: string,
  agentId: number,
  runtimeProfileId?: number
): Promise<IResponse> => {
  return request.post({
    url: `/deal/agent-config/agents/${agentType}/${agentId}/runtime-profile`,
    data: { runtime_profile_id: runtimeProfileId || null }
  })
}
