'use client';

import { useState, useEffect } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Header } from '@/components/layout/Header';
import { BottomNav } from '@/components/layout/BottomNav';
import { StatusBanner } from '@/components/dashboard/StatusBanner';
import { PnLCard } from '@/components/dashboard/PnLCard';
import { LiveChart } from '@/components/dashboard/LiveChart';
import { ActiveTrades } from '@/components/dashboard/ActiveTrades';
import { QuickControls } from '@/components/dashboard/QuickControls';
import { api } from '@/lib/api';
import type { BotStatus, Trade, PricePoint } from '@/lib/types';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchInterval: false,
      retry: 1,
    },
  },
});

export default function Dashboard() {
  const [status, setStatus] = useState<BotStatus | null>(null);
  const [trades, setTrades] = useState<Trade[]>([]);
  const [prices, setPrices] = useState<PricePoint[]>([]);
  const [positions, setPositions] = useState<{ time: number; direction: string; price: number }[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const [statusLoading, setStatusLoading] = useState(true);

  // Fetch initial status
  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const data = await api.getStatus();
        setStatus(data);
        setStatusLoading(false);
      } catch (error) {
        console.error('Failed to fetch status:', error);
        setStatusLoading(false);
      }
    };

    fetchStatus();
    const interval = setInterval(fetchStatus, 3000);
    return () => clearInterval(interval);
  }, []);

  // Fetch trades
  useEffect(() => {
    const fetchTrades = async () => {
      try {
        const data = await api.getTrades(50);
        setTrades(data);
      } catch (error) {
        console.error('Failed to fetch trades:', error);
      }
    };

    fetchTrades();
    const interval = setInterval(fetchTrades, 5000);
    return () => clearInterval(interval);
  }, []);

  // SSE connection for real-time updates
  useEffect(() => {
    const cleanup = api.connectSSE((event) => {
      setIsConnected(true);
      
      try {
        const data = JSON.parse(event.data);
        
        if (event.type === 'price') {
          setPrices((prev) => [...prev.slice(-100), { 
            time: data.timestamp, 
            price: data.price 
          }]);
        } else if (event.type === 'status') {
          setStatus(data);
        } else if (event.type === 'trade') {
          setTrades(data.trades || []);
        }
      } catch (error) {
        console.error('SSE parse error:', error);
      }
    });

    // Set disconnected after 5 seconds without message
    const disconnectTimer = setTimeout(() => {
      setIsConnected(false);
    }, 5000);

    return () => {
      cleanup();
      clearTimeout(disconnectTimer);
    };
  }, []);

  if (statusLoading) {
    return (
      <div className="min-h-screen bg-background p-4">
        <div className="animate-pulse space-y-4">
          <div className="h-16 bg-card rounded-xl" />
          <div className="h-24 bg-card rounded-xl" />
          <div className="h-48 bg-card rounded-xl" />
        </div>
      </div>
    );
  }

  return (
    <QueryClientProvider client={queryClient}>
      <div className="min-h-screen bg-background pb-24">
        <Header status={status} isConnected={isConnected} />
        
        <main className="max-w-7xl mx-auto px-4 py-4">
          <StatusBanner status={status} />
          <PnLCard status={status} />
          <LiveChart prices={prices} positions={positions} />
          <ActiveTrades trades={trades} />
          <QuickControls status={status} />
        </main>
        
        <BottomNav />
      </div>
    </QueryClientProvider>
  );
}
