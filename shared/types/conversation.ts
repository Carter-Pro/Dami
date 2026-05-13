export interface Conversation {
  id: string;
  userRawText: string;
  correctedText: string | null;
  finalText: string;
  confidenceScore: number;
  correctionMethod: 'none' | 'local' | 'user_confirm' | 'remote';
  pluginCalled: string | null;
  replyText: string;
  audioQualityScore: number;
  createdAt: string;
  expiresAt: string;
}
