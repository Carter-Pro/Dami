import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { audioApi } from '../api/client'

export default function Audio() {
  const queryClient = useQueryClient()
  const { data, isLoading } = useQuery({
    queryKey: ['audio-devices'],
    queryFn: () => audioApi.devices(),
    refetchInterval: 5000,
  })

  const updateMutation = useMutation({
    mutationFn: (body: { type: string; device_index: number }) => audioApi.update(body),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['audio-devices'] }),
  })

  const handleSelect = (type: string, idx: number) => {
    updateMutation.mutate({ type, device_index: idx })
  }

  if (isLoading) return <div>加载中...</div>

  return (
    <div>
      <h2>音频设备</h2>

      <h3 style={{ marginTop: 24 }}>输入设备 (麦克风)</h3>
      <table style={{ width: '100%', borderCollapse: 'collapse', marginTop: 8 }}>
        <thead>
          <tr style={{ textAlign: 'left', borderBottom: '1px solid #e0e0e0' }}>
            <th>设备名称</th>
            <th>采样率</th>
            <th>声道</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          {data?.input?.map((d: any) => (
            <tr key={d.index} style={{ borderBottom: '1px solid #f0f0f0' }}>
              <td style={{ padding: 8 }}>{d.name}</td>
              <td style={{ padding: 8 }}>{d.sample_rate} Hz</td>
              <td style={{ padding: 8 }}>{d.channels}</td>
              <td style={{ padding: 8 }}>
                <button onClick={() => handleSelect('input', d.index)}>选择</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3 style={{ marginTop: 32 }}>输出设备 (扬声器)</h3>
      <table style={{ width: '100%', borderCollapse: 'collapse', marginTop: 8 }}>
        <thead>
          <tr style={{ textAlign: 'left', borderBottom: '1px solid #e0e0e0' }}>
            <th>设备名称</th>
            <th>采样率</th>
            <th>声道</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          {data?.output?.map((d: any) => (
            <tr key={d.index} style={{ borderBottom: '1px solid #f0f0f0' }}>
              <td style={{ padding: 8 }}>{d.name}</td>
              <td style={{ padding: 8 }}>{d.sample_rate} Hz</td>
              <td style={{ padding: 8 }}>{d.channels}</td>
              <td style={{ padding: 8 }}>
                <button onClick={() => handleSelect('output', d.index)}>选择</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
