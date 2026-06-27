import { createDealCrudApi } from './shared'
import request from '@/config/axios'

export const dealBuyerConfigApi = {
  ...createDealCrudApi('/deal/buyer-config'),
  runtimeContext: () => request.get({ url: '/deal/buyer-config/runtime-context' })
}
