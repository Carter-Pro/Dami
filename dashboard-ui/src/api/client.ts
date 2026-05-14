import type { SystemStatus } from '../../../shared/types/system-status'
import type { Conversation } from '../../../shared/types/conversation'
import type { Hotword } from '../../../shared/types/hotword'
import type { Plugin } from '../../../shared/types/plugin'
import type { AudioDeviceInfo } from '../../../shared/types/audio'

const BASE = 'http://localhost:9090/api'

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

// ── System ────────────────────────────────────────────

export const systemApi = {
  status: () => api<SystemStatus>('/system/status'),
}

// ── Audio ─────────────────────────────────────────────

export const audioApi = {
  devices: () =>
    api<{ input: AudioDeviceInfo[]; output: AudioDeviceInfo[] }>('/audio/devices'),

  update: (data: { type: string; device_index: number }) =>
    api<{ updated: boolean; type: string; device_index: number }>('/audio/device', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
}

// ── Hotwords ──────────────────────────────────────────

export const hotwordApi = {
  list: (params?: string) =>
    api<{ total: number; items: Hotword[] }>(`/hotwords${params ? `?${params}` : ''}`),

  create: (data: { text: string; pinyin?: string | null; weight?: number }) =>
    api<{ id: number; text: string; weight: number }>('/hotwords', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  delete: (id: number) =>
    api<{ deleted: boolean }>(`/hotwords/${id}`, { method: 'DELETE' }),
}

// ── Conversations ─────────────────────────────────────

export const conversationApi = {
  list: (params?: string) =>
    api<{ total: number; items: Conversation[] }>(
      `/conversations${params ? `?${params}` : ''}`,
    ),

  delete: (id: string) =>
    api<{ deleted: boolean }>(`/conversations/${id}`, { method: 'DELETE' }),
}

// ── Config ────────────────────────────────────────────

export const configApi = {
  get: () => api<{ config: Record<string, string> }>('/config'),

  update: (data: Record<string, string>) =>
    api<{ updated: string[] }>('/config', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
}

// ── Plugins ───────────────────────────────────────────

export const pluginApi = {
  list: () => api<{ plugins: Plugin[] }>('/plugins'),

  toggle: (name: string, enabled: boolean) =>
    api<{ name: string; enabled: boolean }>(`/plugins/${name}/toggle`, {
      method: 'PUT',
      body: JSON.stringify({ enabled }),
    }),

  install: (path: string) =>
    api<{ name: string; version: string }>('/plugins/install', {
      method: 'POST',
      body: JSON.stringify({ source: 'local', path }),
    }),

  remove: (name: string) =>
    api<{ deleted: boolean }>(`/plugins/${name}`, { method: 'DELETE' }),
}
