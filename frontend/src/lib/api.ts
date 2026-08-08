import type { BotStatus, Trade, BotSettings } from './types';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export class ApiClient {
  private baseUrl: string;

  constructor(baseUrl?: string) {
    this.baseUrl = baseUrl || API_URL;
  }

  async getStatus(): Promise<BotStatus> {
    const res = await fetch(`${this.baseUrl}/status`);
    if (!res.ok) throw new Error('Failed to fetch status');
    return res.json();
  }

  async getTrades(limit: number = 50): Promise<Trade[]> {
    const res = await fetch(`${this.baseUrl}/trades?limit=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch trades');
    return res.json();
  }

  async haltBot(): Promise<void> {
    const res = await fetch(`${this.baseUrl}/control`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'halt' }),
    });
    if (!res.ok) throw new Error('Failed to halt bot');
  }

  async resumeBot(): Promise<void> {
    const res = await fetch(`${this.baseUrl}/control`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'resume' }),
    });
    if (!res.ok) throw new Error('Failed to resume bot');
  }

  async getSettings(): Promise<BotSettings> {
    const res = await fetch(`${this.baseUrl}/settings`);
    if (!res.ok) throw new Error('Failed to fetch settings');
    return res.json();
  }

  async updateSettings(settings: Partial<BotSettings>): Promise<void> {
    const res = await fetch(`${this.baseUrl}/settings`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(settings),
    });
    if (!res.ok) throw new Error('Failed to update settings');
  }

  connectSSE(onEvent: (event: MessageEvent) => void): () => void {
    const eventSource = new EventSource(`${this.baseUrl}/stream`);
    
    eventSource.onmessage = onEvent;
    
    eventSource.onerror = () => {
      console.log('SSE connection error, reconnecting...');
      eventSource.close();
      setTimeout(() => {
        this.connectSSE(onEvent);
      }, 3000);
    };

    return () => {
      eventSource.close();
    };
  }
}

export const api = new ApiClient();
