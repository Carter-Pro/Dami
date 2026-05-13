import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { hotwordApi } from '../api/client'

export default function Hotwords() {
  const queryClient = useQueryClient()
  const { data } = useQuery({ queryKey: ['hotwords'], queryFn: () => hotwordApi.list('sort=weight&limit=100') })
  const [newText, setNewText] = useState('')

  const addMutation = useMutation({
    mutationFn: (text: string) => hotwordApi.create({ text }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['hotwords'] }); setNewText('') },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => hotwordApi.delete(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['hotwords'] }),
  })

  return (
    <div>
      <h2>热词管理</h2>
      <div style={{ marginTop: 16, display: 'flex', gap: 8 }}>
        <input
          value={newText}
          onChange={(e) => setNewText(e.target.value)}
          placeholder="添加热词..."
          style={{ flex: 1, padding: 8 }}
        />
        <button onClick={() => newText && addMutation.mutate(newText)} style={{ padding: '8px 16px' }}>
          添加
        </button>
      </div>
      <table style={{ width: '100%', marginTop: 16, borderCollapse: 'collapse' }}>
        <thead>
          <tr style={{ textAlign: 'left', borderBottom: '1px solid #e0e0e0' }}>
            <th>热词</th><th>权重</th><th>来源</th><th>使用次数</th><th>操作</th>
          </tr>
        </thead>
        <tbody>
          {data?.items?.map((hw: any) => (
            <tr key={hw.id} style={{ borderBottom: '1px solid #f0f0f0' }}>
              <td style={{ padding: 8 }}>{hw.text}</td>
              <td style={{ padding: 8 }}>{(hw.weight * 100).toFixed(0)}%</td>
              <td style={{ padding: 8 }}>{hw.source}</td>
              <td style={{ padding: 8 }}>{hw.usage_count}</td>
              <td style={{ padding: 8 }}>
                <button onClick={() => deleteMutation.mutate(hw.id)}>删除</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
