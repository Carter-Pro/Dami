import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Navbar from './components/Navbar'
import Status from './pages/Status'
import Hotwords from './pages/Hotwords'
import Conversations from './pages/Conversations'
import Audio from './pages/Audio'
import Config from './pages/Config'
import Plugins from './pages/Plugins'

const queryClient = new QueryClient()

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div style={{ display: 'flex', minHeight: '100vh' }}>
          <Navbar />
          <main style={{ flex: 1, padding: 24 }}>
            <Routes>
              <Route path="/" element={<Status />} />
              <Route path="/hotwords" element={<Hotwords />} />
              <Route path="/conversations" element={<Conversations />} />
              <Route path="/audio" element={<Audio />} />
              <Route path="/config" element={<Config />} />
              <Route path="/plugins" element={<Plugins />} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
