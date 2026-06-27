import { createDealCrudApi } from './shared'
import request from '@/config/axios'

export const dealVendorConfigApi = {
  ...createDealCrudApi('/deal/vendor-config'),
  runtimeContext: () => request.get({ url: '/deal/vendor-config/runtime-context' })
}
