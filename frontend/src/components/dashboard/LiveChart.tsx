'use client';

import { useMemo } from 'react';
import { GlassCard } from '@/components/ui/GlassCard';
import type { PricePoint, ChartData } from '@/lib/types';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';

interface LiveChartProps {
  prices: PricePoint[];
  strikePrice?: number;
  positions?: { time: number; direction: string; price: number }[];
}

export function LiveChart({ prices, strikePrice, positions = [] }: LiveChartProps) {
  const chartData = useMemo(() => {
    if (!prices || prices.length === 0) return [];
    
    return prices.map((p) => ({
      time: p.time,
      price: p.price,
      timeLabel: new Date(p.time * 1000).toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit',
      }),
    }));
  }, [prices]);
  
  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="glass-card p-3 text-sm">
          <div className="text-text-muted mb-1">{label}</div>
          <div className="text-text-primary font-semibold tabular-nums">
            ${payload[0].value.toLocaleString(undefined, { 
              minimumFractionDigits: 0, 
              maximumFractionDigits: 0 
            })}
          </div>
        </div>
      );
    }
    return null;
  };
  
  if (chartData.length === 0) {
    return (
      <GlassCard className="h-48 flex items-center justify-center">
        <span className="text-text-muted">Menunggu data harga...</span>
      </GlassCard>
    );
  }
  
  const minPrice = Math.min(...chartData.map(d => d.price));
  const maxPrice = Math.max(...chartData.map(d => d.price));
  const priceRange = maxPrice - minPrice;
  
  return (
    <GlassCard className="p-4 mb-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-text-primary font-semibold">BTC/USD Live</h3>
        <div className="text-xs text-text-muted">5m window</div>
      </div>
      
      <div className="h-48">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData}>
            <defs>
              <linearGradient id="priceGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
              </linearGradient>
            </defs>
            
            <XAxis
              dataKey="timeLabel"
              tick={{ fill: '#64748b', fontSize: 10 }}
              axisLine={false}
              tickLine={false}
              minTickGap={30}
            />
            
            <YAxis
              domain={[minPrice - priceRange * 0.1, maxPrice + priceRange * 0.1]}
              tick={{ fill: '#64748b', fontSize: 10 }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(value) => `$${Math.round(value).toLocaleString()}`}
              width={60}
            />
            
            {strikePrice && (
              <ReferenceLine
                y={strikePrice}
                stroke="#f59e0b"
                strokeDasharray="3 3"
                label={{ 
                  value: 'Strike', 
                  fill: '#f59e0b', 
                  fontSize: 10,
                  position: 'right'
                }}
              />
            )}
            
            {positions.map((pos, i) => (
              <ReferenceLine
                key={i}
                y={pos.price}
                stroke={pos.direction === 'UP' ? '#10b981' : '#ef4444'}
                strokeDasharray="3 3"
                label={{
                  value: pos.direction,
                  fill: pos.direction === 'UP' ? '#10b981' : '#ef4444',
                  fontSize: 10,
                  position: 'left'
                }}
              />
            ))}
            
            <Area
              type="monotone"
              dataKey="price"
              stroke="#3b82f6"
              strokeWidth={2}
              fill="url(#priceGradient)"
              animationDuration={300}
            />
            
            <Tooltip content={<CustomTooltip />} />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </GlassCard>
  );
}
