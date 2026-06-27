import request from '@/config/axios'

export interface DealCrudApi {
  meta: () => Promise<IResponse>
  list: (resource: string, params?: any) => Promise<IResponse>
  create: (resource: string, data: any) => Promise<IResponse>
  update: (resource: string, data: any) => Promise<IResponse>
  remove: (resource: string, data: number[]) => Promise<IResponse>
  detail: (resource: string, dataId: number) => Promise<IResponse>
}

export const createDealCrudApi = (baseUrl: string): DealCrudApi => ({
  meta: () => request.get({ url: `${baseUrl}/meta/resources` }),
  list: (resource: string, params: any = {}) =>
    request.get({ url: `${baseUrl}/${resource}`, params }),
  create: (resource: string, data: any) => request.post({ url: `${baseUrl}/${resource}`, data }),
  update: (resource: string, data: any) =>
    request.put({ url: `${baseUrl}/${resource}/${data.id}`, data }),
  remove: (resource: string, data: number[]) =>
    request.delete({ url: `${baseUrl}/${resource}`, data }),
  detail: (resource: string, dataId: number) =>
    request.get({ url: `${baseUrl}/${resource}/${dataId}` })
})
