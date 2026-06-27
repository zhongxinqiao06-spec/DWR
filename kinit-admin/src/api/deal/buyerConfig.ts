import { createDealCrudApi } from './shared'
import request from '@/config/axios'

export const dealBuyerConfigApi = {
  ...createDealCrudApi('/deal/buyer-config'),
  runtimeContext: () => request.get({ url: '/deal/buyer-config/runtime-context' }),
  listDataScopes: (profileId: number) =>
    request.get({ url: `/deal/buyer-config/profiles/${profileId}/data-scopes` }),
  addDataScope: (profileId: number, data: any) =>
    request.post({ url: `/deal/buyer-config/profiles/${profileId}/data-scopes`, data }),
  removeDataScopes: (profileId: number, ids: number[]) =>
    request.delete({
      url: `/deal/buyer-config/profiles/${profileId}/data-scopes`,
      params: { ids: ids.join(',') }
    }),
  generateProfile: (profileId: number, data: any) =>
    request.post({ url: `/deal/buyer-config/profiles/${profileId}/generate`, data }),
  listRoles: (profileId: number) =>
    request.get({ url: `/deal/buyer-config/profiles/${profileId}/roles` }),
  updateRole: (profileId: number, roleId: number, data: any) =>
    request.put({ url: `/deal/buyer-config/profiles/${profileId}/roles/${roleId}`, data }),
  listGenerationRuns: (profileId: number) =>
    request.get({ url: `/deal/buyer-config/profiles/${profileId}/generation-runs` })
}
