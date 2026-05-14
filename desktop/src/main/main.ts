import { app, BrowserWindow } from 'electron'
import { createTray, updateTrayState } from '../tray/tray'
import { enableAutoLaunch } from '../tray/autolaunch'

let mainWindow: BrowserWindow | null = null

function createWindow(): void {
  mainWindow = new BrowserWindow({
    width: 900,
    height: 680,
    title: 'Dami 语音助手',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
    },
  })
  mainWindow.loadURL('http://localhost:5173')
  mainWindow.on('closed', () => {
    mainWindow = null
  })
}

app.whenReady().then(() => {
  createTray()
  enableAutoLaunch()
  updateTrayState('idle')
  // macOS: keep app running when all windows are closed
})

app.on('window-all-closed', () => {
  // keep running in tray on macOS
})

app.on('activate', () => {
  if (mainWindow === null) {
    createWindow()
  }
})
