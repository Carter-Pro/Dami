import { Tray, nativeImage } from 'electron'
import { createMenu } from './menu'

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
  createMenu(tray, 'idle')
}

export function updateTrayState(state: string) {
  if (tray) {
    tray.setTitle(STATES[state] || STATES.idle)
    createMenu(tray, state)
  }
}
