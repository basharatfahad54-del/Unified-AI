import clsx from 'clsx';
import { Sparkles } from 'lucide-react';
import type { PatternMatch } from '@/types';
import { signalName } from '@/lib/detection';

export default function SignalBreakdown({
  signals,
  suggestions,
  highlighted,
}: {
  signals: PatternMatch[];
  suggestions: string[];
  highlighted: string[];
}) {
  const max = Math.max(1, ...signals.map((signal) => signal.count));

  return (
    <div className="space-y-5">
      <div>
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-white">Detected pattern families</h3>
          <span className="chip">{signals.length} tracked</span>
        </div>
        {signals.length ? (
          <div className="space-y-2">
            {signals.map((signal) => (
              <div key={signal.pattern} className="rounded-xl border border-[var(--border)] bg-[var(--panel-soft)] p-3.5">
                <div className="flex items-center justify-between gap-3">
                  <span className="text-[0.82rem] font-medium text-[var(--text)]">{signalName(signal.pattern)}</span>
                  <span className="chip tabular-nums">{signal.count}×</span>
                </div>
                <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/5">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-violet-500 via-indigo-400 to-cyan-400"
                    style={{ width: `${Math.max(8, (signal.count / max) * 100)}%` }}
                  />
                </div>
                {signal.examples?.length ? (
                  <div className="mt-2 space-y-1">
                    {signal.examples.slice(0, 2).map((example, index) => (
                      <p key={index} className="truncate text-[0.72rem] text-[var(--faint)]">
                        “{example}”
                      </p>
                    ))}
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        ) : (
          <p className="rounded-xl border border-[var(--border)] bg-[var(--panel-soft)] p-4 text-sm text-[var(--muted)]">
            No tracked AI-writing pattern family matched this document.
          </p>
        )}
      </div>

      {highlighted.length ? (
        <div>
          <h3 className="mb-2 text-sm font-semibold text-white">Flagged excerpts</h3>
          <div className="space-y-1.5">
            {highlighted.map((segment, index) => (
              <p
                key={index}
                className={clsx(
                  'rounded-lg border border-rose-400/15 bg-rose-500/5 px-3 py-2 text-[0.75rem] leading-relaxed text-[var(--muted)]',
                )}
              >
                “{segment}”
              </p>
            ))}
          </div>
        </div>
      ) : null}

      {suggestions.length ? (
        <div>
          <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-white">
            <Sparkles size={14} className="text-violet-300" /> Editorial suggestions
          </h3>
          <ul className="space-y-1.5">
            {suggestions.map((suggestion, index) => (
              <li
                key={index}
                className="rounded-lg border border-[var(--border)] bg-[var(--panel-soft)] px-3 py-2 text-[0.76rem] leading-relaxed text-[var(--muted)]"
              >
                {suggestion}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}
