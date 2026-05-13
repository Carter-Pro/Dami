const BASE = 'http://localhost:9090/api'

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

export const systemApi = {
  status: () => api<any>('/system/status'),
}

export const audioApi = {
  devices: () => api<any>('/audio/devices'),
  update: (data: any) => api<any>('/audio/device', { method: 'PUT', body: JSON.stringify(data) }),
}

export const hotwordApi = {
  list: (params?: string) => api<any>(`/hotwords${params ? `?${params}` : ''}`),
  create: (data: any) => api<any>('/hotwords', { method: 'POST', body: JSON.stringify(data) }),
  delete: (id: number) => api<any>(`/hotwords/${id}`, { method: 'DELETE' }),
}

export const conversationApi = {
  list: (params?: string) => api<any>(`/conversations${params ? `?${params}` : ''}`),
  delete: (id: string) => api<any>(`/conversations/${id}`, { method: 'DELETE' }),
}

export const configApi = {
  get: () => api<any>('/config'),
  update: (data: Record<string, string>) => api<any>('/config', { method: 'PUT', body: JSON.stringify(data) }),
}

export const pluginApi = {
  list: () => api<any>('/plugins'),
  toggle: (name: string, enabled: boolean) => api<any>(`/plugins/${name}/toggle`, { method: 'PUT', body: JSON.stringify({ enabled }) }),
  install: (path: string) => api<any>('/plugins/install', { method: 'POST', body: JSON.stringify({ source: 'local', path }) }),
  remove: (name: string) => api<any>(`/plugins/${name}`, { method: 'DELETE' }),
}
