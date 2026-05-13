export interface SystemStatus {
  cpuPercent: number;
  memoryMb: number;
  models: {
    kws: 'loaded' | 'unloaded';
    asr: 'loaded' | 'unloaded';
    tts: 'loaded' | 'unloaded';
    llm: 'loaded' | 'unloaded';
  };
  networkOnline: boolean;
  state: 'idle' | 'listening' | 'processing' | 'replying' | 'error';
  uptimeSeconds: number;
}
