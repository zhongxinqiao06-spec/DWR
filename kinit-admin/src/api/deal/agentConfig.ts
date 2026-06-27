import request from '@/config/axios'
import { createDealCrudApi } from './shared'

export const dealAgentConfigApi = createDealCrudApi('/deal/agent-config')

export const getDealWorkflowOptionsApi = (): Promise<IResponse> => {
  return request.get({ url: '/deal/agent-config/workflow-options' })
}
