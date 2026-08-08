'use client';

import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { cn, formatCurrency, formatNumber, formatPercent } from '@/lib/utils';

interface AnimatedNumberProps {
  value: number;
  format?: 'currency' | 'number' | 'percent';
  decimals?: number;
  className?: string;
  flashOnChange?: boolean;
}

export function AnimatedNumber({
  value,
  format = 'number',
  decimals = 2,
  className,
  flashOnChange = true,
}: AnimatedNumberProps) {
  const prevValueRef = useRef<number>(value);
  const [flashColor, setFlashColor] = useState<'green' | 'red' | null>(null);

  useEffect(() => {
    if (flashOnChange && value !== prevValueRef.current) {
      const color = value > prevValueRef.current ? 'green' : 'red';
      setFlashColor(color);
      
      const timer = setTimeout(() => setFlashColor(null), 500);
      prevValueRef.current = value;
      
      return () => clearTimeout(timer);
    }
  }, [value, flashOnChange]);

  const formattedValue = 
    format === 'currency' ? formatCurrency(value, decimals) :
    format === 'percent' ? formatPercent(value) :
    formatNumber(value, decimals);

  return (
    <motion.span
      className={cn(
        className,
        flashColor === 'green' && 'text-accent-green',
        flashColor === 'red' && 'text-accent-red'
      )}
      animate={{ scale: flashColor ? [1, 1.05, 1] : 1 }}
      transition={{ duration: 0.3 }}
    >
      {formattedValue}
    </motion.span>
  );
}
