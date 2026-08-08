'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { ArrowUpRight, ArrowDownRight, CheckCircle, XCircle } from 'lucide-react';
import { Header } from '@/components/layout/Header';
import { BottomNav } from '@/components/layout/BottomNav';
import { GlassCard } from '@/components/ui/GlassCard';
import { api } from '@/lib/api';
import type { Trade } from '@/lib/types';
import { cn, formatCurrency, formatRelativeTime, getPnlColor, getDirectionColor, getDirectionBg } from '@/lib/utils';
import { useQuery } from '@tanstack/react-query';

type FilterType = 'all' | 'wins' | 'losses' | 'open';

export default function TradesPage() {
  const [filter, setFilter] = useState<FilterType>('all');
  
  const { data: trades = [], isLoading } = useQuery({
    queryKey: ['trades'],
    queryFn: () => api.getTrades(100),
    refetchInterval: 5000,
  });
  
  const filteredTrades = trades.filter((trade) => {
    if (filter === 'open') return trade.status === 'open';
    if (filter === 'wins') return trade.status === 'closed' && trade.pnl > 0;
    if (filter === 'losses') return trade.status === 'closed' && trade.pnl < 0;
    return true;
  });
  
  const filters: { key: FilterType; label: string }[] = [
    { key: 'all', label: 'All' },
    { key: 'wins', label: 'Wins' },
    { key: 'losses', label: 'Losses' },
    { key: 'open', label: 'Open' },
  ];
  
  return (
    <div className="min-h-screen bg-background pb-24">
      <Header status={null} isConnected={true} />
      
      <main className="max-w-7xl mx-auto px-4 py-4">
        <h1 className="text-2xl font-bold text-text-primary mb-4">Trade History</h1>
        
        {/* Filter Tabs */}
        <div className="flex gap-2 mb-4 overflow-x-auto">
          {filters.map((f) => (
            <motion.button
              key={f.key}
              whileTap={{ scale: 0.95 }}
              onClick={() => setFilter(f.key)}
              className={cn(
                'px-4 py-2 rounded-xl text-sm font-medium whitespace-nowrap transition-colors',
                filter === f.key
                  ? 'bg-accent-blue text-white'
                  : 'bg-card text-text-secondary hover:bg-elevated'
              )}
            >
              {f.label}
            </motion.button>
          ))}
        </div>
        
        {/* Trades List */}
        {isLoading ? (
          <div className="space-y-3">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-20 bg-card rounded-xl animate-pulse" />
            ))}
          </div>
        ) : filteredTrades.length === 0 ? (
          <GlassCard className="p-8 text-center">
            <p className="text-text-muted">No trades found</p>
          </GlassCard>
        ) : (
          <div className="space-y-3">
            {filteredTrades.map((trade) => (
              <motion.div
                key={trade.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                layout
              >
                <GlassCard className="p-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className={cn(
                        'p-2 rounded-lg',
                        getDirectionBg(trade.direction)
                      )}>
                        {trade.direction === 'UP' ? (
                          <ArrowUpRight className={cn('w-5 h-5', getDirectionColor(trade.direction))} />
                        ) : (
                          <ArrowDownRight className={cn('w-5 h-5', getDirectionColor(trade.direction))} />
                        )}
                      </div>
                      
                      <div>
                        <div className="flex items-center gap-2">
                          <span className={cn('font-semibold', getDirectionColor(trade.direction))}>
                            {trade.direction}
                          </span>
                          <span className={cn(
                            'text-xs px-2 py-0.5 rounded-full',
                            trade.status === 'open' ? 'bg-accent-amber/20 text-accent-amber' :
                            trade.pnl > 0 ? 'bg-accent-green/20 text-accent-green' :
                            'bg-accent-red/20 text-accent-red'
                          )}>
                            {trade.status === 'open' ? 'OPEN' : trade.pnl > 0 ? 'WIN' : 'LOSS'}
                          </span>
                        </div>
                        <div className="text-xs text-text-muted mt-1">
                          {formatRelativeTime(trade.timestamp)}
                        </div>
                      </div>
                    </div>
                    
                    <div className="text-right">
                      <div className={cn('text-lg font-bold tabular-nums', getPnlColor(trade.pnl))}>
                        {trade.pnl !== 0 ? formatCurrency(trade.pnl) : '-'}
                      </div>
                      <div className="text-xs text-text-secondary">
                        ${trade.size_usdc.toFixed(2)} @ {trade.entry_price.toFixed(3)}
                      </div>
                    </div>
                  </div>
                </GlassCard>
              </motion.div>
            ))}
          </div>
        )}
      </main>
      
      <BottomNav />
    </div>
  );
}
