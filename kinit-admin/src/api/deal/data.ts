import request from '@/config/axios'
import { createDealCrudApi, DealCrudApi } from './shared'

export const dealDataApi = {
  ...createDealCrudApi('/deal/data'),
  miningSearch: (data: any) => request.post({ url: '/deal/data/mining/search', data })
} as DealCrudApi & {
  miningSearch: (data: any) => Promise<IResponse>
}
