import request from '@/config/axios'
import { createDealCrudApi, DealCrudApi } from './shared'

export const dealDataApi = {
  ...createDealCrudApi('/deal/data'),
  miningSearch: (data: any) => request.post({ url: '/deal/data/mining/search', data }),
  parseRequirementFile: (data: FormData) =>
    request.post({
      url: '/deal/data/requirements/parse-file',
      headersType: 'multipart/form-data',
      data
    })
} as DealCrudApi & {
  miningSearch: (data: any) => Promise<IResponse>
  parseRequirementFile: (data: FormData) => Promise<IResponse>
}
