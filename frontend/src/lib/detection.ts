import type { Classification, DetectionLabel } from '@/types';

export interface LabelMeta {
  title: string;
  short: string;
  description: string;
  hex: string;
  dot: string;
  text: string;
  chip: string;
  bar: string;
  mark: string;
  soft: string;
}

export const LABEL_META: Record<DetectionLabel, LabelMeta> = {
  strong_ai: {
    title: 'Strong AI-like pattern',
    short: 'Strong AI',
    description: 'Dense cluster of tracked AI-writing tells.',
    hex: '#fb7185',
    dot: 'bg-rose-400',
    text: 'text-rose-300',
    chip: 'border-rose-400/30 bg-rose-500/10 text-rose-200',
    bar: 'from-rose-500 to-rose-400',
    mark: 'mark-strong_ai',
    soft: 'bg-rose-500/10',
  },
  mixed: {
    title: 'Mixed / uncertain',
    short: 'Mixed',
    description: 'AI-tell patterns mixed with varied phrasing.',
    hex: '#fbbf24',
    dot: 'bg-amber-300',
    text: 'text-amber-200',
    chip: 'border-amber-400/30 bg-amber-500/10 text-amber-100',
    bar: 'from-amber-500 to-amber-300',
    mark: 'mark-mixed',
    soft: 'bg-amber-500/10',
  },
  weak_ai: {
    title: 'Weak AI signals',
    short: 'Weak AI',
    description: 'Isolated AI-tell patterns, low density.',
    hex: '#60a5fa',
    dot: 'bg-sky-400',
    text: 'text-sky-300',
    chip: 'border-sky-400/30 bg-sky-500/10 text-sky-100',
    bar: 'from-sky-500 to-sky-400',
    mark: 'mark-weak_ai',
    soft: 'bg-sky-500/10',
  },
  human_like: {
    title: 'More human-like',
    short: 'Human-like',
    description: 'Few or none of the tracked patterns.',
    hex: '#34d399',
    dot: 'bg-emerald-400',
    text: 'text-emerald-300',
    chip: 'border-emerald-400/30 bg-emerald-500/10 text-emerald-100',
    bar: 'from-emerald-500 to-emerald-400',
    mark: 'mark-human_like',
    soft: 'bg-emerald-500/10',
  },
};

export const LABEL_ORDER: DetectionLabel[] = ['strong_ai', 'mixed', 'weak_ai', 'human_like'];

export const CLASSIFICATION_META: Record<
  Classification,
  { title: string; label: DetectionLabel; blurb: string }
> = {
  strong_ai_signals: {
    title: 'Strong AI-like signals',
    label: 'strong_ai',
    blurb: 'The overall heuristic estimate sits in the strong-signal band.',
  },
  mixed_signals: {
    title: 'Mixed signals',
    label: 'mixed',
    blurb: 'Some sections resemble AI-writing patterns, others look more natural.',
  },
  weak_ai_signals: {
    title: 'Weak AI-like signals',
    label: 'weak_ai',
    blurb: 'A few patterns were detected, but the evidence is limited.',
  },
  mostly_human_like: {
    title: 'Mostly human-like',
    label: 'human_like',
    blurb: 'Few tracked AI-writing signals were found by this analyzer.',
  },
};

export const SIGNAL_LABELS: Record<string, string> = {
  chatbot_residue: 'Chatbot residue',
  significance_inflation: 'Inflated significance language',
  ai_vocabulary: 'Generic AI-favoured vocabulary',
  staged_openers: 'Staged opener phrasing',
  not_x_but_y: 'Contrastive “not X but Y”',
  rule_of_three: 'Rule-of-three listing',
  vague_attribution: 'Vague attribution',
  filler_transitions: 'Filler transitions',
  passive_voice_hint: 'Passive-voice hint',
  emdash_overuse: 'Em dash usage',
};

export function signalName(signal: string): string {
  return SIGNAL_LABELS[signal] || signal.replace(/_/g, ' ');
}

export function pct(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—';
  return `${Number(value).toFixed(digits)}%`;
}

export function num(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—';
  return Number(value).toFixed(digits);
}

export function formatTimestamp(value: string | null | undefined): string {
  if (!value) return 'Not available';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}

export function makeReportId(): string {
  const now = new Date();
  const stamp = [
    now.getUTCFullYear(),
    String(now.getUTCMonth() + 1).padStart(2, '0'),
    String(now.getUTCDate()).padStart(2, '0'),
  ].join('');
  const random =
    typeof crypto !== 'undefined' && 'randomUUID' in crypto
      ? crypto.randomUUID().replace(/-/g, '').slice(0, 8)
      : Math.random().toString(16).slice(2, 10).padEnd(8, '0');
  return `UAH-${stamp}-${random.toUpperCase()}`;
}

export function classTitle(classification: Classification): string {
  return CLASSIFICATION_META[classification]?.title ?? classification.replace(/_/g, ' ');
}
