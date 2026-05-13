import { Tray, Menu, nativeImage } from 'electron'
import path from 'path'

let tray: Tray | null = null

const STATES: Record<string, string> = {
  idle: '🟢',
  listening: '🎙️',
  processing: '⏳',
  replying: '🔊',
  error: '🔴',
}

export function createTray() {
  tray = new Tray(nativeImage.createEmpty())
  tray.setTitle(STATES.idle)
  updateMenu('idle')
}

export function updateTrayState(state: string) {
  if (tray) {
    tray.setTitle(STATES[state] || STATES.idle)
  }
}

function updateMenu(state: string) {
  if (!tray) return
  const contextMenu = Menu.buildFromTemplate([
    { label: `状态: ${state}`, enabled: false },
    { type: 'separator' },
    { label: '打开 Dashboard', click: () => { require('electron').shell.openExternal('http://localhost:5173') } },
    { type: 'separator' },
    { label: '退出语音助手', role: 'quit' },
  ])
  tray.setContextMenu(contextMenu)
}
