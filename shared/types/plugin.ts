export interface Plugin {
  name: string;
  version: string;
  description: string;
  permissions: ('network' | 'filesystem' | 'audio')[];
  enabled: boolean;
  installedAt: string;
}
