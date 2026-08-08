'use client';

import { motion } from 'framer-motion';
import { cn } from '@/lib/utils';

interface GlassCardProps {
  children: React.ReactNode;
  className?: string;
  onClick?: () => void;
  glow?: 'green' | 'red' | 'blue' | 'none';
  delay?: number;
}

export function GlassCard({ 
  children, 
  className, 
  onClick, 
  glow = 'none',
  delay = 0 
}: GlassCardProps) {
  const glowClass = {
    green: 'shadow-glow-green',
    red: 'shadow-glow-red',
    blue: 'shadow-glow-blue',
    none: '',
  }[glow];

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: 'easeOut', delay }}
      whileTap={onClick ? { scale: 0.98 } : undefined}
      onClick={onClick}
      className={cn(
        'glass-card',
        glowClass,
        onClick && 'cursor-pointer active:scale-95 transition-transform',
        className
      )}
    >
      {children}
    </motion.div>
  );
}
