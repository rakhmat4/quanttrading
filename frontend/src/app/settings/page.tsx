'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { Settings as SettingsIcon, TrendingUp, Shield, Save } from 'lucide-react';
import { Header } from '@/components/layout/Header';
import { BottomNav } from '@/components/layout/BottomNav';
import { GlassCard } from '@/components/ui/GlassCard';
import { api } from '@/lib/api';
import type { BotSettings } from '@/lib/types';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';

export default function SettingsPage() {
  const queryClient = useQueryClient();
  const [localSettings, setLocalSettings] = useState<Partial<BotSettings>>({});
  
  const { data: settings, isLoading } = useQuery({
    queryKey: ['settings'],
    queryFn: () => api.getSettings(),
  });
  
  const saveMutation = useMutation({
    mutationFn: (newSettings: Partial<BotSettings>) => api.updateSettings(newSettings),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['settings'] });
      setLocalSettings({});
    },
  });
  
  if (isLoading) {
    return (
      <div className="min-h-screen bg-background p-4">
        <div className="animate-pulse space-y-4">
          <div className="h-16 bg-card rounded-xl" />
          <div className="h-32 bg-card rounded-xl" />
        </div>
      </div>
    );
  }
  
  const currentSettings = { ...settings, ...localSettings };
  
  return (
    <div className="min-h-screen bg-background pb-24">
      <Header status={null} isConnected={true} />
      
      <main className="max-w-7xl mx-auto px-4 py-4">
        <h1 className="text-2xl font-bold text-text-primary mb-4">Settings</h1>
        
        {/* Mode Selection */}
        <GlassCard className="p-4 mb-4">
          <div className="flex items-center gap-3 mb-4">
            <SettingsIcon className="w-5 h-5 text-accent-blue" />
            <h2 className="text-lg font-semibold text-text-primary">Trading Mode</h2>
          </div>
          
          <div className="grid grid-cols-2 gap-3">
            <motion.button
              whileTap={{ scale: 0.95 }}
              onClick={() => setLocalSettings({ ...localSettings, mode: 'paper' })}
              className={`py-3 px-4 rounded-xl font-medium transition-colors ${
                currentSettings?.mode === 'paper'
                  ? 'bg-accent-green text-white'
                  : 'bg-card text-text-secondary hover:bg-elevated'
              }`}
            >
              Paper Trading
            </motion.button>
            
            <motion.button
              whileTap={{ scale: 0.95 }}
              onClick={() => setLocalSettings({ ...localSettings, mode: 'live' })}
              className={`py-3 px-4 rounded-xl font-medium transition-colors ${
                currentSettings?.mode === 'live'
                  ? 'bg-accent-red text-white'
                  : 'bg-card text-text-secondary hover:bg-elevated'
              }`}
            >
              Live Trading
            </motion.button>
          </div>
          
          <p className="text-xs text-text-muted mt-3">
            ⚠️ Paper trading uses simulated orders. Live trading executes real orders on Polymarket.
          </p>
        </GlassCard>
        
        {/* Strategy Settings */}
        <GlassCard className="p-4 mb-4">
          <div className="flex items-center gap-3 mb-4">
            <TrendingUp className="w-5 h-5 text-accent-purple" />
            <h2 className="text-lg font-semibold text-text-primary">Strategy</h2>
          </div>
          
          <div className="space-y-4">
            <div>
              <label className="text-sm text-text-secondary mb-2 block">
                Minimum Edge: {(currentSettings?.strategy?.min_edge || 0.06) * 100}%
              </label>
              <input
                type="range"
                min="1"
                max="20"
                value={(currentSettings?.strategy?.min_edge || 0.06) * 100}
                onChange={(e) => setLocalSettings({
                  ...localSettings,
                  strategy: { ...currentSettings?.strategy, min_edge: parseInt(e.target.value) / 100 }
                })}
                className="w-full accent-accent-blue"
              />
            </div>
            
            <div>
              <label className="text-sm text-text-secondary mb-2 block">
                No Entry Before Close: {currentSettings?.strategy?.no_entry_before_close_s || 45}s
              </label>
              <input
                type="range"
                min="15"
                max="120"
                value={currentSettings?.strategy?.no_entry_before_close_s || 45}
                onChange={(e) => setLocalSettings({
                  ...localSettings,
                  strategy: { ...currentSettings?.strategy, no_entry_before_close_s: parseInt(e.target.value) }
                })}
                className="w-full accent-accent-blue"
              />
            </div>
          </div>
        </GlassCard>
        
        {/* Risk Settings */}
        <GlassCard className="p-4 mb-4">
          <div className="flex items-center gap-3 mb-4">
            <Shield className="w-5 h-5 text-accent-amber" />
            <h2 className="text-lg font-semibold text-text-primary">Risk Management</h2>
          </div>
          
          <div className="space-y-4">
            <div>
              <label className="text-sm text-text-secondary mb-2 block">
                Kelly Fraction: {(currentSettings?.risk?.kelly_fraction || 0.25) * 100}%
              </label>
              <input
                type="range"
                min="5"
                max="100"
                value={(currentSettings?.risk?.kelly_fraction || 0.25) * 100}
                onChange={(e) => setLocalSettings({
                  ...localSettings,
                  risk: { ...currentSettings?.risk, kelly_fraction: parseInt(e.target.value) / 100 }
                })}
                className="w-full accent-accent-blue"
              />
            </div>
            
            <div>
              <label className="text-sm text-text-secondary mb-2 block">
                Max Position: ${currentSettings?.risk?.max_position_usdc || 50}
              </label>
              <input
                type="range"
                min="5"
                max="500"
                value={currentSettings?.risk?.max_position_usdc || 50}
                onChange={(e) => setLocalSettings({
                  ...localSettings,
                  risk: { ...currentSettings?.risk, max_position_usdc: parseInt(e.target.value) }
                })}
                className="w-full accent-accent-blue"
              />
            </div>
            
            <div>
              <label className="text-sm text-text-secondary mb-2 block">
                Max Daily Loss: ${currentSettings?.risk?.max_daily_loss_usdc || 100}
              </label>
              <input
                type="range"
                min="10"
                max="1000"
                value={currentSettings?.risk?.max_daily_loss_usdc || 100}
                onChange={(e) => setLocalSettings({
                  ...localSettings,
                  risk: { ...currentSettings?.risk, max_daily_loss_usdc: parseInt(e.target.value) }
                })}
                className="w-full accent-accent-blue"
              />
            </div>
          </div>
        </GlassCard>
        
        {/* Save Button */}
        <motion.button
          whileTap={{ scale: 0.95 }}
          onClick={() => saveMutation.mutate(localSettings)}
          disabled={Object.keys(localSettings).length === 0 || saveMutation.isPending}
          className="w-full py-4 bg-accent-blue hover:bg-accent-blue/80 disabled:bg-text-muted rounded-xl font-semibold text-white flex items-center justify-center gap-2 transition-colors"
        >
          {saveMutation.isPending ? (
            <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
          ) : (
            <>
              <Save className="w-5 h-5" />
              <span>Save Settings</span>
            </>
          )}
        </motion.button>
      </main>
      
      <BottomNav />
    </div>
  );
}
