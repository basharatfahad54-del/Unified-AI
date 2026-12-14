import clsx from 'clsx';
import type { DetectionLabel } from '@/types';
import { LABEL_META, LABEL_ORDER, pct } from '@/lib/detection';

interface LegendProps {
  percentages?: Record<string, number> | null;
  counts?: Record<string, number> | null;
  active?: DetectionLabel | null;
  onSelect?: (label: DetectionLabel) => void;
  compact?: boolean;
  className?: string;
}

export default function Legend({ percentages, counts, active, onSelect, compact = false, className }: LegendProps) {
  return (
    <div className={clsx('flex flex-wrap items-center gap-2', className)}>
      {LABEL_ORDER.map((label) => {
        const meta = LABEL_META[label];
        const interactive = Boolean(onSelect);
        return (
          <button
            key={label}
            type="button"
            onClick={interactive ? () => onSelect?.(label) : undefined}
            className={clsx(
              'inline-flex items-center gap-2 rounded-full border px-2.5 py-1 text-[0.7rem] font-medium transition',
              meta.chip,
              interactive ? 'hover:brightness-125' : 'cursor-default',
              active === label && 'ring-1 ring-white/40',
            )}
          >
            <span className={clsx('h-1.5 w-1.5 rounded-full', meta.dot)} />
            <span>{compact ? meta.short : meta.title}</span>
            {percentages?.[label] !== undefined ? (
              <span className="tabular-nums text-white/90">{pct(percentages[label], 1)}</span>
            ) : null}
            {!percentages && counts?.[label] !== undefined ? (
              <span className="tabular-nums text-white/80">{counts[label]}</span>
            ) : null}
          </button>
        );
      })}
    </div>
  );
}
