import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { conversationApi } from '../api/client'

export default function Conversations() {
  const queryClient = useQueryClient()
  const { data } = useQuery({ queryKey: ['conversations'], queryFn: () => conversationApi.list() })
  const del = useMutation({
    mutationFn: (id: string) => conversationApi.delete(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['conversations'] }),
  })

  return (
    <div>
      <h2>对话历史</h2>
      {data?.items?.map((c: any) => (
        <div key={c.id} style={{ background: '#f9f9f9', padding: 12, marginTop: 8, borderRadius: 8 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
            <span style={{ fontSize: 12, color: '#666' }}>{new Date(c.created_at).toLocaleString()}</span>
            <span style={{ fontSize: 12 }}>置信度: {(c.confidence_score * 100).toFixed(0)}% | 方法: {c.correction_method}</span>
          </div>
          <div><strong>用户:</strong> {c.user_raw_text}</div>
          {c.corrected_text && <div><strong>纠正:</strong> {c.corrected_text}</div>}
          <div><strong>回复:</strong> {c.reply_text}</div>
          <button onClick={() => del.mutate(c.id)} style={{ marginTop: 8 }}>删除</button>
        </div>
      ))}
    </div>
  )
}
