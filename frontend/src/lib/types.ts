export interface BotStatus {
  mode: string;
  running: boolean;
  current_market: string | null;
  btc_price: number;
  btc_change_1m: number;
  total_trades: number;
  total_pnl: number;
  daily_stats: DailyStats;
  timestamp: number;
}

export interface DailyStats {
  total_trades: number;
  open_trades: number;
  closed_trades: number;
  wins: number;
  losses: number;
  win_rate: number;
  total_pnl: number;
  equity: number;
  is_halted: boolean;
  halt_reason: string;
}

export interface Trade {
  id: string;
  timestamp: number;
  direction: 'UP' | 'DOWN';
  size_usdc: number;
  entry_price: number;
  exit_price?: number;
  pnl: number;
  status: 'open' | 'closed';
  market_slug?: string;
  edge?: number;
  confidence?: number;
}

export interface PricePoint {
  time: number;
  price: number;
}

export interface ChartData {
  prices: PricePoint[];
  positions: { time: number; direction: string; price: number }[];
}

export interface BotSettings {
  mode: string;
  strategy: {
    min_edge: number;
    no_entry_before_close_s: number;
    vol_threshold: number;
    max_trades_per_window: number;
  };
  risk: {
    kelly_fraction: number;
    max_position_usdc: number;
    max_daily_loss_usdc: number;
    max_drawdown_pct: number;
  };
}
