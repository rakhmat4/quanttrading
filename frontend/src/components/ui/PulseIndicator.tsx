import { cn } from '@/lib/utils';

interface PulseIndicatorProps {
  status: 'active' | 'paused' | 'error' | 'offline';
  size?: 'sm' | 'md' | 'lg';
}

const sizeClasses = {
  sm: 'w-2 h-2',
  md: 'w-3 h-3',
  lg: 'w-4 h-4',
};

const colorClasses = {
  active: 'bg-accent-green',
  paused: 'bg-accent-amber',
  error: 'bg-accent-red',
  offline: 'bg-text-muted',
};

export function PulseIndicator({ status, size = 'md' }: PulseIndicatorProps) {
  const isActive = status === 'active';
  
  return (
    <span className="relative flex items-center justify-center">
      {isActive && (
        <span className={cn(
          'absolute inline-flex rounded-full opacity-75 animate-ping',
          sizeClasses[size],
          colorClasses[status]
        )} />
      )}
      <span className={cn(
        'relative inline-flex rounded-full',
        sizeClasses[size],
        colorClasses[status]
      )} />
    </span>
  );
}
