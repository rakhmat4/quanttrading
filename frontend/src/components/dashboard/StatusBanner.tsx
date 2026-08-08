'use client';

import { motion, AnimatePresence } from 'framer-motion';
import { AlertTriangle, CheckCircle, Clock } from 'lucide-react';
import type { BotStatus } from '@/lib/types';

interface StatusBannerProps {
  status: BotStatus | null;
}

export function StatusBanner({ status }: StatusBannerProps) {
  const isHalted = status?.daily_stats?.is_halted;
  
  return (
    <AnimatePresence mode="wait">
      {isHalted ? (
        <motion.div
          key="halted"
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -20 }}
          className="bg-accent-red/20 border border-accent-red/30 rounded-xl p-4 mb-4"
        >
          <div className="flex items-center gap-3">
            <AlertTriangle className="w-6 h-6 text-accent-red flex-shrink-0" />
            <div className="flex-1">
              <h3 className="text-accent-red font-semibold">Trading Dihentikan</h3>
              <p className="text-text-secondary text-sm">
                {status.daily_stats.halt_reason || 'Alasan tidak tersedia'}
              </p>
            </div>
          </div>
        </motion.div>
      ) : (
        <motion.div
          key="active"
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -20 }}
          className="bg-accent-green/20 border border-accent-green/30 rounded-xl p-4 mb-4"
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <CheckCircle className="w-6 h-6 text-accent-green flex-shrink-0" />
              <div>
                <h3 className="text-accent-green font-semibold">Bot Aktif</h3>
                <p className="text-text-secondary text-sm">
                  {status?.current_market || 'Mencari pasar...'}
                </p>
              </div>
            </div>
            {status?.current_market && (
              <div className="flex items-center gap-2 text-text-muted text-sm">
                <Clock className="w-4 h-4" />
                <span>5m window</span>
              </div>
            )}
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
