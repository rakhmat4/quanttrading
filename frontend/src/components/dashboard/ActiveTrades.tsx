'use client';

import { motion, AnimatePresence } from 'framer-motion';
import { ArrowUpRight, ArrowDownRight } from 'lucide-react';
import { GlassCard } from '@/components/ui/GlassCard';
import type { Trade } from '@/lib/types';
import { cn, formatRelativeTime, getDirectionColor, getDirectionBg } from '@/lib/utils';

interface ActiveTradesProps {
  trades: Trade[];
}

export function ActiveTrades({ trades }: ActiveTradesProps) {
  const openTrades = trades.filter((t) => t.status === 'open');
  
  if (openTrades.length === 0) {
    return (
      <GlassCard className="p-6 mb-4">
        <div className="text-center text-text-muted">
          <p className="text-sm">Tidak ada posisi terbuka</p>
          <p className="text-xs mt-1">Menunggu sinyal trading...</p>
        </div>
      </GlassCard>
    );
  }
  
  return (
    <GlassCard className="p-4 mb-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-text-primary font-semibold">Posisi Aktif</h3>
        <span className="text-xs text-accent-amber bg-accent-amber/20 px-2 py-1 rounded-full">
          {openTrades.length} open
        </span>
      </div>
      
      <AnimatePresence mode="popLayout">
        <div className="space-y-2">
          {openTrades.map((trade) => (
            <motion.div
              key={trade.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              layout
              className="bg-elevated rounded-xl p-3 border border-border"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className={cn(
                    'p-2 rounded-lg',
                    getDirectionBg(trade.direction)
                  )}>
                    {trade.direction === 'UP' ? (
                      <ArrowUpRight className={`w-5 h-5 ${getDirectionColor(trade.direction)}`} />
                    ) : (
                      <ArrowDownRight className={`w-5 h-5 ${getDirectionColor(trade.direction)}`} />
                    )}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className={`font-semibold ${getDirectionColor(trade.direction)}`}>
                        {trade.direction}
                      </span>
                      <span className="text-xs text-text-muted">
                        {formatRelativeTime(trade.timestamp)}
                      </span>
                    </div>
                    <div className="text-xs text-text-secondary mt-1">
                      Entry: ${trade.entry_price.toFixed(3)} • Size: ${trade.size_usdc.toFixed(2)}
                    </div>
                  </div>
                </div>
                
                <div className="text-right">
                  {trade.edge && (
                    <div className="text-xs text-text-muted">
                      Edge: {(trade.edge * 100).toFixed(1)}%
                    </div>
                  )}
                  {trade.confidence && (
                    <div className="text-xs text-accent-blue">
                      Conf: {(trade.confidence * 100).toFixed(0)}%
                    </div>
                  )}
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      </AnimatePresence>
    </GlassCard>
  );
}
