import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { configApi } from '../api/client'

export default function Config() {
  const queryClient = useQueryClient()
  const { data } = useQuery({ queryKey: ['config'], queryFn: () => configApi.get() })
  const updateMutation = useMutation({
    mutationFn: (updates: Record<string, string>) => configApi.update(updates),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['config'] }),
  })

  const handleSave = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    const updates: Record<string, string> = {}
    form.forEach((v, k) => { updates[k] = v as string })
    updateMutation.mutate(updates)
  }

  return (
    <div>
      <h2>系统配置</h2>
      <form onSubmit={handleSave} style={{ marginTop: 16, maxWidth: 500 }}>
        {[
          { key: 'wake_word', label: '唤醒词', default: '你好助手' },
          { key: 'voice_style', label: '音色', default: 'female_soft' },
          { key: 'confidence_direct', label: '直接使用阈值', default: '0.82' },
          { key: 'confidence_local', label: '本地纠正阈值', default: '0.75' },
          { key: 'confidence_confirm', label: '用户确认阈值', default: '0.65' },
          { key: 'silence_timeout', label: '静默超时(秒)', default: '2.5' },
          { key: 'history_retention_days', label: '对话保留天数', default: '30' },
          { key: 'wake_feedback_type', label: '唤醒反馈方式', default: 'tts' },
          { key: 'wake_feedback_text', label: '唤醒反馈文本', default: '请说' },
        ].map(({ key, label, default: dv }) => (
          <div key={key} style={{ marginBottom: 12 }}>
            <label style={{ display: 'block', marginBottom: 4 }}>{label}</label>
            <input
              name={key}
              defaultValue={data?.config?.[key] ?? dv}
              style={{ width: '100%', padding: 8 }}
            />
          </div>
        ))}
        <button type="submit" style={{ padding: '10px 24px', marginTop: 8 }}>
          保存配置
        </button>
      </form>
    </div>
  )
}
