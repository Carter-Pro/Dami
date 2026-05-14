import { app } from 'electron'

export function enableAutoLaunch(): void {
  app.setLoginItemSettings({
    openAtLogin: true,
    path: app.getPath('exe'),
  })
}

export function disableAutoLaunch(): void {
  app.setLoginItemSettings({
    openAtLogin: false,
  })
}

export function isAutoLaunchEnabled(): boolean {
  return app.getLoginItemSettings().openAtLogin
}
