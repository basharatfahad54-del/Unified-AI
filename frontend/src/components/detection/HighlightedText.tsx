import { useMemo } from 'react';
import clsx from 'clsx';
import type { SentenceAnalysis } from '@/types';
import { LABEL_META } from '@/lib/detection';

interface HighlightedTextProps {
  text: string;
  sentences: SentenceAnalysis[];
  selectedIndex?: number | null;
  onSelect?: (index: number | null) => void;
  className?: string;
}

interface Span {
  index: number;
  start: number;
  end: number;
  label: SentenceAnalysis['label'];
  text: string;
}

export default function HighlightedText({
  text,
  sentences,
  selectedIndex,
  onSelect,
  className,
}: HighlightedTextProps) {
  const spans = useMemo<Span[]>(() => {
    return sentences
      .filter((s) => {
        if (!Number.isFinite(s.start) || !Number.isFinite(s.end)) return false;
        if (s.start < 0 || s.end <= s.start || s.end > text.length) return false;
        return text.slice(s.start, s.end) === s.text;
      })
      .map((s) => ({ index: s.index, start: s.start, end: s.end, label: s.label, text: s.text }))
      .sort((a, b) => a.start - b.start);
  }, [sentences, text]);

  if (!text.trim()) {
    return <p className={clsx('text-sm text-[var(--muted)]', className)}>No source text available.</p>;
  }

  if (!spans.length) {
    return <p className={clsx('whitespace-pre-wrap text-sm leading-7 text-[var(--text)]', className)}>{text}</p>;
  }

  const nodes: React.ReactNode[] = [];
  let cursor = 0;

  spans.forEach((span) => {
    if (span.start > cursor) {
      nodes.push(<span key={`gap-${cursor}`}>{text.slice(cursor, span.start)}</span>);
    }
    const meta = LABEL_META[span.label] ?? LABEL_META.human_like;
    const selected = selectedIndex === span.index;
    nodes.push(
      <mark
        key={`sentence-${span.index}`}
        id={`hl-sentence-${span.index}`}
        data-sentence-index={span.index}
        title={`Sentence ${span.index + 1} · ${meta.title} · click to inspect`}
        onClick={(event) => {
          event.stopPropagation();
          onSelect?.(selected ? null : span.index);
        }}
        className={clsx(
          'label-mark',
          meta.mark,
          selected && 'mark-selected',
          onSelect && 'cursor-pointer',
        )}
      >
        {text.slice(span.start, span.end)}
      </mark>,
    );
    cursor = span.end;
  });

  if (cursor < text.length) {
    nodes.push(<span key={`tail-${cursor}`}>{text.slice(cursor)}</span>);
  }

  return (
    <div
      className={clsx('whitespace-pre-wrap text-[0.88rem] leading-[1.9] text-[var(--text)]', className)}
      onClick={() => onSelect?.(null)}
    >
      {nodes}
    </div>
  );
}
