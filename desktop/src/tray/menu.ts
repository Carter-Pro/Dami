import { Menu, shell } from 'electron'
import type { Tray } from 'electron'

export function createMenu(tray: Tray, state: string): void {
  const contextMenu = Menu.buildFromTemplate([
    { label: `状态: ${state}`, enabled: false },
    { type: 'separator' },
    {
      label: '打开 Dashboard',
      click: (): void => {
        shell.openExternal('http://localhost:5173')
      },
    },
    { type: 'separator' },
    {
      label: '显示状态',
      click: (): void => {
        tray.setTitle(`🟢 运行中`)
        setTimeout(() => tray.setTitle(''), 3000)
      },
    },
    { type: 'separator' },
    { label: '退出语音助手', role: 'quit' },
  ])
  tray.setContextMenu(contextMenu)
}
