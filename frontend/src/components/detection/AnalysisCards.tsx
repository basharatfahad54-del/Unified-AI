import clsx from 'clsx';
import { ChevronRight } from 'lucide-react';
import type { ParagraphAnalysis, SentenceAnalysis } from '@/types';
import { LABEL_META, pct, signalName } from '@/lib/detection';
import LabelBadge from '@/components/ui/LabelBadge';

export function SentenceCard({
  sentence,
  position,
  selected,
  onSelect,
}: {
  sentence: SentenceAnalysis;
  position: number;
  selected?: boolean;
  onSelect?: () => void;
}) {
  const meta = LABEL_META[sentence.label] ?? LABEL_META.human_like;
  return (
    <button
      type="button"
      id={`sentence-card-${sentence.index}`}
      onClick={onSelect}
      className={clsx(
        'group w-full rounded-2xl border p-4 text-left transition',
        selected
          ? 'border-violet-400/60 bg-violet-500/10 shadow-[0_0_36px_-16px_rgba(139,92,246,0.9)]'
          : 'border-[var(--border)] bg-[var(--panel-soft)] hover:border-[var(--border-strong)] hover:bg-white/[0.05]',
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span className="flex h-6 w-6 items-center justify-center rounded-md border border-[var(--border)] bg-black/25 text-[0.66rem] font-semibold text-[var(--muted)]">
            {position}
          </span>
          <LabelBadge label={sentence.label} />
        </div>
        <div className="flex items-center gap-1.5 text-[0.72rem] text-[var(--muted)]">
          <span className={clsx('font-semibold tabular-nums', meta.text)}>{pct(sentence.ai_likelihood, 1)}</span>
          <span>heuristic score</span>
          <ChevronRight size={13} className="opacity-0 transition group-hover:opacity-70" />
        </div>
      </div>

      <p className="mt-2.5 text-[0.86rem] leading-relaxed text-[var(--text)]">{sentence.text}</p>

      <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
        <span className="chip">
          Paragraph {sentence.paragraph_index + 1}
        </span>
        <span className="chip">{sentence.word_count} words</span>
        {sentence.signals.slice(0, 3).map((signal) => (
          <span key={signal} className={clsx('chip', meta.chip)}>
            {signalName(signal)}
          </span>
        ))}
        {sentence.signals.length > 3 ? <span className="chip">+{sentence.signals.length - 3} more</span> : null}
      </div>

      {sentence.explanation ? (
        <p className="mt-2 text-[0.72rem] leading-relaxed text-[var(--faint)]">{sentence.explanation}</p>
      ) : null}
    </button>
  );
}

export function ParagraphCard({
  paragraph,
  position,
  selected,
  onSelect,
}: {
  paragraph: ParagraphAnalysis;
  position: number;
  selected?: boolean;
  onSelect?: () => void;
}) {
  const meta = LABEL_META[paragraph.label] ?? LABEL_META.human_like;
  return (
    <button
      type="button"
      id={`paragraph-card-${paragraph.index}`}
      onClick={onSelect}
      className={clsx(
        'w-full rounded-2xl border p-4 text-left transition',
        selected
          ? 'border-violet-400/60 bg-violet-500/10 shadow-[0_0_36px_-16px_rgba(139,92,246,0.9)]'
          : 'border-[var(--border)] bg-[var(--panel-soft)] hover:border-[var(--border-strong)] hover:bg-white/[0.05]',
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span className="flex h-6 items-center justify-center rounded-md border border-[var(--border)] bg-black/25 px-2 text-[0.66rem] font-semibold uppercase tracking-wider text-[var(--muted)]">
            P{position}
          </span>
          <LabelBadge label={paragraph.label} />
        </div>
        <span className={clsx('text-[0.75rem] font-semibold tabular-nums', meta.text)}>
          {pct(paragraph.ai_likelihood, 1)}
        </span>
      </div>

      <p className="mt-2.5 line-clamp-4 text-[0.85rem] leading-relaxed text-[var(--text)]">{paragraph.text}</p>

      <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
        <span className="chip">{paragraph.sentence_count} sentences</span>
        <span className="chip">{paragraph.word_count} words</span>
        {paragraph.signals.slice(0, 3).map((signal) => (
          <span key={signal} className={clsx('chip', meta.chip)}>
            {signalName(signal)}
          </span>
        ))}
      </div>

      {paragraph.explanation ? (
        <p className="mt-2 text-[0.72rem] leading-relaxed text-[var(--faint)]">{paragraph.explanation}</p>
      ) : null}
    </button>
  );
}
