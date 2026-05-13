import { useQuery } from '@tanstack/react-query'
import { systemApi } from '../api/client'

export default function Status() {
  const { data } = useQuery({ queryKey: ['status'], queryFn: () => systemApi.status(), refetchInterval: 5000 })

  return (
    <div>
      <h2>系统状态</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 16, marginTop: 16 }}>
        <StatusCard label="CPU占用" value={`${data?.cpu_percent ?? 0}%`} />
        <StatusCard label="内存" value={`${data?.memory_mb ?? 0} MB`} />
        <StatusCard label="网络" value={data?.network_online ? '在线' : '离线'} />
        <StatusCard label="状态" value={data?.uptime_seconds ? `运行中 (${Math.floor(data.uptime_seconds / 60)}m)` : '未知'} />
      </div>
      <h3 style={{ marginTop: 24 }}>模型状态</h3>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12, marginTop: 12 }}>
        {['kws', 'asr', 'tts', 'llm'].map((m) => (
          <StatusCard key={m} label={m.toUpperCase()} value={data?.models?.[m] ?? '未加载'} />
        ))}
      </div>
    </div>
  )
}

function StatusCard({ label, value }: { label: string; value: string }) {
  return (
    <div style={{ background: '#f9f9f9', padding: 16, borderRadius: 8, border: '1px solid #e0e0e0' }}>
      <div style={{ fontSize: 12, color: '#666' }}>{label}</div>
      <div style={{ fontSize: 24, fontWeight: 600, marginTop: 4 }}>{value}</div>
    </div>
  )
}
