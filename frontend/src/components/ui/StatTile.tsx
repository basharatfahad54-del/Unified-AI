import clsx from 'clsx';
import type { LucideIcon } from 'lucide-react';

interface StatTileProps {
  label: string;
  value: React.ReactNode;
  hint?: string;
  icon?: LucideIcon;
  accent?: 'violet' | 'cyan' | 'rose' | 'emerald' | 'amber';
  className?: string;
}

const ACCENTS: Record<NonNullable<StatTileProps['accent']>, string> = {
  violet: 'from-violet-500/20 to-transparent text-violet-200 border-violet-400/20',
  cyan: 'from-cyan-500/20 to-transparent text-cyan-200 border-cyan-400/20',
  rose: 'from-rose-500/20 to-transparent text-rose-200 border-rose-400/20',
  emerald: 'from-emerald-500/20 to-transparent text-emerald-200 border-emerald-400/20',
  amber: 'from-amber-500/20 to-transparent text-amber-100 border-amber-400/20',
};

export default function StatTile({ label, value, hint, icon: Icon, accent = 'violet', className }: StatTileProps) {
  return (
    <div
      className={clsx(
        'stat-glow relative overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--panel-soft)] p-4',
        className,
      )}
    >
      <div className={clsx('absolute inset-x-0 top-0 h-16 bg-gradient-to-b opacity-70', ACCENTS[accent])} />
      <div className="relative flex items-start justify-between gap-3">
        <div>
          <div className="text-[0.65rem] font-semibold uppercase tracking-[0.18em] text-[var(--faint)]">{label}</div>
          <div className="mt-1.5 text-xl font-semibold tracking-tight text-white">{value}</div>
          {hint ? <div className="mt-1 text-[0.7rem] text-[var(--muted)]">{hint}</div> : null}
        </div>
        {Icon ? (
          <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--border)] bg-black/20">
            <Icon size={15} className="text-[var(--muted)]" />
          </div>
        ) : null}
      </div>
    </div>
  );
}
