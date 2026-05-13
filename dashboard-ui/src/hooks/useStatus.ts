import { useEffect, useState } from 'react'

interface SystemStatus {
  cpuPercent: number
  memoryMb: number
  models: Record<string, string>
  networkOnline: boolean
  state: string
  uptimeSeconds: number
}

export function useStatus() {
  const [status, setStatus] = useState<SystemStatus | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const ws = new WebSocket('ws://localhost:9090/ws/status')
    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data)
        if (msg.type === 'status') {
          setStatus(msg.data)
        }
      } catch { /* ignore */ }
    }
    ws.onerror = () => setError('WebSocket connection failed')
    ws.onclose = () => setError('WebSocket disconnected')
    return () => ws.close()
  }, [])

  return { status, error }
}
