import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { pluginApi } from '../api/client'

export default function Plugins() {
  const queryClient = useQueryClient()
  const { data } = useQuery({ queryKey: ['plugins'], queryFn: () => pluginApi.list() })
  const [installPath, setInstallPath] = useState('')

  const toggleMutation = useMutation({
    mutationFn: ({ name, enabled }: { name: string; enabled: boolean }) => pluginApi.toggle(name, enabled),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['plugins'] }),
  })

  const installMutation = useMutation({
    mutationFn: (path: string) => pluginApi.install(path),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['plugins'] }); setInstallPath('') },
  })

  const removeMutation = useMutation({
    mutationFn: (name: string) => pluginApi.remove(name),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['plugins'] }),
  })

  return (
    <div>
      <h2>插件管理</h2>
      <div style={{ marginTop: 16, display: 'flex', gap: 8, marginBottom: 24 }}>
        <input
          value={installPath}
          onChange={(e) => setInstallPath(e.target.value)}
          placeholder="插件路径..."
          style={{ flex: 1, padding: 8 }}
        />
        <button onClick={() => installPath && installMutation.mutate(installPath)} style={{ padding: '8px 16px' }}>
          安装
        </button>
      </div>
      {data?.plugins?.map((p: any) => (
        <div key={p.name} style={{ background: '#f9f9f9', padding: 12, marginTop: 8, borderRadius: 8 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <strong>{p.name}</strong> <span style={{ color: '#666' }}>v{p.version}</span>
              <p style={{ margin: '4px 0', fontSize: 14 }}>{p.description}</p>
              <span style={{ fontSize: 12, color: '#888' }}>权限: {p.permissions?.join(', ') || '无'}</span>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button onClick={() => toggleMutation.mutate({ name: p.name, enabled: !p.enabled })}>
                {p.enabled ? '禁用' : '启用'}
              </button>
              <button onClick={() => removeMutation.mutate(p.name)}>卸载</button>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}
