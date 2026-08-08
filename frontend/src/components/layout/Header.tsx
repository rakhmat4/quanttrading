'use client';

import { motion } from 'framer-motion';
import { Wifi, WifiOff } from 'lucide-react';
import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { PulseIndicator } from '@/components/ui/PulseIndicator';
import type { BotStatus } from '@/lib/types';
import { cn } from '@/lib/utils';

interface HeaderProps {
  status: BotStatus | null;
  isConnected: boolean;
}

export function Header({ status, isConnected }: HeaderProps) {
  return (
    <header className="sticky top-0 z-50 glass backdrop-blur-xl border-b border-border">
      <div className="max-w-7xl mx-auto px-4 py-3">
        <div className="flex items-center justify-between">
          {/* Left: Logo and Status */}
          <div className="flex items-center gap-3">
            <motion.div
              className="w-10 h-10 rounded-xl bg-gradient-to-br from-accent-blue to-accent-purple flex items-center justify-center"
              whileHover={{ scale: 1.05 }}
            >
              <span className="text-white font-bold text-lg">P</span>
            </motion.div>
            
            <div>
              <h1 className="text-text-primary font-semibold">PolyBot</h1>
              <div className="flex items-center gap-2">
                <PulseIndicator 
                  status={status?.running ? 'active' : 'paused'} 
                  size="sm" 
                />
                <span className="text-xs text-text-secondary capitalize">
                  {status?.mode || 'paper'} mode
                </span>
              </div>
            </div>
          </div>
          
          {/* Right: BTC Price */}
          <div className="flex items-center gap-4">
            <div className="hidden sm:block text-right">
              <div className="text-xs text-text-muted">BTC/USD</div>
              <AnimatedNumber
                value={status?.btc_price || 0}
                format="currency"
                decimals={0}
                className="text-lg font-bold text-text-primary tabular-nums"
                flashOnChange={true}
              />
            </div>
            
            <div className={cn(
              'p-2 rounded-lg',
              isConnected ? 'bg-accent-green/20' : 'bg-accent-red/20'
            )}>
              {isConnected ? (
                <Wifi className="w-5 h-5 text-accent-green" />
              ) : (
                <WifiOff className="w-5 h-5 text-accent-red" />
              )}
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
