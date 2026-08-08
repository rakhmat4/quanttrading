'use client';

import { Wallet, Target, TrendingUp } from 'lucide-react';
import { GlassCard } from '@/components/ui/GlassCard';
import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import type { BotStatus } from '@/lib/types';
import { getPnlColor } from '@/lib/utils';

interface PnLCardProps {
  status: BotStatus | null;
}

export function PnLCard({ status }: PnLCardProps) {
  const dailyStats = status?.daily_stats;
  const dailyPnl = dailyStats?.total_pnl || 0;
  const equity = dailyStats?.equity || 1000;
  const winRate = dailyStats?.win_rate || 0;
  const wins = dailyStats?.wins || 0;
  const losses = dailyStats?.losses || 0;
  const totalTrades = dailyStats?.total_trades || 0;
  const openTrades = dailyStats?.open_trades || 0;
  
  return (
    <div className="grid grid-cols-3 gap-3 mb-4">
      {/* Main P&L Card */}
      <GlassCard 
        className="col-span-2 p-4"
        glow={dailyPnl >= 0 ? 'green' : 'red'}
      >
        <div className="flex items-center justify-between mb-2">
          <span className="text-text-muted text-sm">Daily P&L</span>
          <TrendingUp className={`w-5 h-5 ${getPnlColor(dailyPnl)}`} />
        </div>
        <AnimatedNumber
          value={dailyPnl}
          format="currency"
          decimals={2}
          className="text-3xl font-bold tabular-nums"
          flashOnChange={true}
        />
        <div className="mt-2 pt-2 border-t border-border-light">
          <div className="flex items-center justify-between">
            <span className="text-text-muted text-xs">Equity</span>
            <AnimatedNumber
              value={equity}
              format="currency"
              decimals={2}
              className="text-sm font-medium text-text-secondary tabular-nums"
            />
          </div>
        </div>
      </GlassCard>
      
      {/* Win Rate Card */}
      <GlassCard className="p-4">
        <div className="flex items-center justify-between mb-2">
          <Target className="w-5 h-5 text-accent-purple" />
        </div>
        <div className="text-2xl font-bold text-text-primary mb-1">
          {(winRate * 100).toFixed(0)}%
        </div>
        <div className="text-xs text-text-muted">Win Rate</div>
        <div className="mt-2 text-xs text-text-secondary">
          {wins}W / {losses}L
        </div>
      </GlassCard>
      
      {/* Total Trades Card */}
      <GlassCard className="col-span-3 p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-accent-blue/20 rounded-lg">
              <Wallet className="w-5 h-5 text-accent-blue" />
            </div>
            <div>
              <div className="text-text-muted text-sm">Total Trades</div>
              <div className="text-xl font-bold text-text-primary tabular-nums">
                {totalTrades}
              </div>
            </div>
          </div>
          <div className="text-right">
            <div className="text-text-muted text-xs">Open</div>
            <div className="text-lg font-semibold text-accent-amber tabular-nums">
              {openTrades}
            </div>
          </div>
        </div>
      </GlassCard>
    </div>
  );
}
