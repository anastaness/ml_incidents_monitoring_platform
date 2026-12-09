import axios from 'axios'
export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || '', headers: { 'Content-Type': 'application/json' } })
api.interceptors.request.use(config => {
  const token = localStorage.getItem('ml_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})
export function errorMessage(error: any) {
  const detail = error?.response?.data?.detail
  if (Array.isArray(detail)) return detail.map((x: any) => x.msg).join('. ')
  return detail || error?.message || 'Не удалось выполнить запрос'
}
export type User = { id: number; login: string }
export type Incident = { id:number; title:string; description:string|null; incident_type:string; status:string; owner_id:number; ml_model_id:number|null; created_at:string }
export type Model = { id:number; slug:string; name:string; description:string; purpose:string; status:string; demo_metrics:Record<string, any>; metrics_updated_at:string; created_at:string }
export type Permission = { id:number; user_id:number; incident_id:number; can_read:boolean; can_update:boolean; can_delete:boolean }
export type AccessRequest = { id:number; incident_id:number; requester_id:number; target_user_id:number; can_read:boolean; can_update:boolean; can_delete:boolean; message:string|null; status:string; created_at:string; resolved_at:string|null; resolved_by:number|null }
export type Audit = { id:number; incident_id:number|null; actor_id:number|null; action:string; details:Record<string,any>; created_at:string }
