import { useEffect, useId, useState } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import clsx from 'clsx';

interface ScoreRingProps {
  value: number;
  size?: number;
  stroke?: number;
  from?: string;
  to?: string;
  caption?: string;
  sublabel?: string;
  className?: string;
  suffix?: string;
}

function useCountUp(target: number, duration = 1100) {
  const reduce = useReducedMotion();
  const [value, setValue] = useState(reduce ? target : 0);

  useEffect(() => {
    if (reduce) {
      setValue(target);
      return;
    }
    let frame = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const progress = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      setValue(target * eased);
      if (progress < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [target, duration, reduce]);

  return value;
}

export default function ScoreRing({
  value,
  size = 208,
  stroke = 12,
  from = '#8b5cf6',
  to = '#22d3ee',
  caption,
  sublabel,
  className,
  suffix = '%',
}: ScoreRingProps) {
  const reduce = useReducedMotion();
  const gradientId = `ring-${useId().replace(/[^a-zA-Z0-9]/g, '')}`;
  const clamped = Math.max(0, Math.min(100, Number(value) || 0));
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - clamped / 100);
  const display = useCountUp(clamped);

  return (
    <div className={clsx('relative inline-flex items-center justify-center', className)} style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <defs>
          <linearGradient id={gradientId} x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor={from} />
            <stop offset="100%" stopColor={to} />
          </linearGradient>
        </defs>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="rgba(148,163,255,0.12)"
          strokeWidth={stroke}
        />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={`url(#${gradientId})`}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={reduce ? false : { strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: offset }}
          transition={{ duration: 1.3, ease: [0.22, 1, 0.36, 1] }}
          style={{ filter: `drop-shadow(0 0 10px ${from}66)` }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <div className="flex items-baseline gap-0.5">
          <span className="text-4xl font-semibold tracking-tight text-white tabular-nums">{display.toFixed(1)}</span>
          <span className="text-base font-medium text-[var(--muted)]">{suffix}</span>
        </div>
        {caption ? (
          <div className="mt-1 px-6 text-[0.66rem] font-semibold uppercase tracking-[0.2em] text-[var(--muted)]">
            {caption}
          </div>
        ) : null}
        {sublabel ? <div className="mt-1 max-w-[9rem] text-[0.65rem] leading-snug text-[var(--faint)]">{sublabel}</div> : null}
      </div>
    </div>
  );
}
