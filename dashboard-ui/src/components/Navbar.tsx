import { NavLink } from 'react-router-dom'

const navItems = [
  { to: '/', label: '系统状态' },
  { to: '/hotwords', label: '热词管理' },
  { to: '/conversations', label: '对话历史' },
  { to: '/audio', label: '音频设备' },
  { to: '/config', label: '系统配置' },
  { to: '/plugins', label: '插件管理' },
]

export default function Navbar() {
  return (
    <nav style={{ width: 180, background: '#f5f5f5', padding: 16 }}>
      <h3 style={{ marginBottom: 24 }}>语音助手</h3>
      {navItems.map(({ to, label }) => (
        <NavLink
          key={to}
          to={to}
          style={({ isActive }) => ({
            display: 'block',
            padding: '8px 12px',
            marginBottom: 4,
            borderRadius: 6,
            textDecoration: 'none',
            color: isActive ? '#fff' : '#333',
            background: isActive ? '#007aff' : 'transparent',
          })}
        >
          {label}
        </NavLink>
      ))}
    </nav>
  )
}
