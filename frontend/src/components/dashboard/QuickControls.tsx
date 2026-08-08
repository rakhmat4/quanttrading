'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { useRouter } from 'next/navigation';
import { Pause, Play, Settings as SettingsIcon } from 'lucide-react';
import { GlassCard } from '@/components/ui/GlassCard';
import { api } from '@/lib/api';
import type { BotStatus } from '@/lib/types';

interface QuickControlsProps {
  status: BotStatus | null;
}

export function QuickControls({ status }: QuickControlsProps) {
  const router = useRouter();
  const [isLoading, setIsLoading] = useState(false);
  
  const isHalted = status?.daily_stats?.is_halted;
  
  const handleToggle = async () => {
    setIsLoading(true);
    try {
      if (isHalted) {
        await api.resumeBot();
      } else {
        await api.haltBot();
      }
    } catch (error) {
      console.error('Failed to toggle bot:', error);
    } finally {
      setIsLoading(false);
    }
  };
  
  return (
    <GlassCard className="p-4 mb-4">
      <div className="grid grid-cols-2 gap-3">
        {/* Halt/Resume Button */}
        <motion.button
          whileTap={{ scale: 0.95 }}
          onClick={handleToggle}
          disabled={isLoading}
          className={`flex items-center justify-center gap-2 py-3 px-4 rounded-xl font-medium transition-colors ${
            isHalted
              ? 'bg-accent-green hover:bg-accent-green/80 text-white'
              : 'bg-accent-red hover:bg-accent-red/80 text-white'
          } ${isLoading ? 'opacity-50 cursor-not-allowed' : ''}`}
        >
          {isLoading ? (
            <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
          ) : isHalted ? (
            <>
              <Play className="w-5 h-5" />
              <span>Resume</span>
            </>
          ) : (
            <>
              <Pause className="w-5 h-5" />
              <span>Halt</span>
            </>
          )}
        </motion.button>
        
        {/* Settings Button */}
        <motion.button
          whileTap={{ scale: 0.95 }}
          onClick={() => router.push('/settings')}
          className="flex items-center justify-center gap-2 py-3 px-4 rounded-xl font-medium bg-accent-blue/20 hover:bg-accent-blue/30 text-accent-blue transition-colors"
        >
          <SettingsIcon className="w-5 h-5" />
          <span>Settings</span>
        </motion.button>
      </div>
    </GlassCard>
  );
}
