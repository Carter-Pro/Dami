export interface Hotword {
  id: number;
  text: string;
  pinyin: string | null;
  weight: number;
  source: 'preset' | 'rss_weibo' | 'rss_zhihu' | 'rss_douyin' | 'user_feedback' | 'training_data';
  createdAt: string;
  lastUsedAt: string;
  usageCount: number;
  ttlDays: number;
  permanent: boolean;
}
