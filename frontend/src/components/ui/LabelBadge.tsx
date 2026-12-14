import clsx from 'clsx';
import type { DetectionLabel } from '@/types';
import { LABEL_META } from '@/lib/detection';

interface LabelBadgeProps {
  label: DetectionLabel;
  size?: 'sm' | 'md';
  icon?: React.ReactNode;
  className?: string;
}

export default function LabelBadge({ label, size = 'sm', icon, className }: LabelBadgeProps) {
  const meta = LABEL_META[label] ?? LABEL_META.human_like;
  return (
    <span
      className={clsx(
        'inline-flex items-center gap-1.5 rounded-full border font-semibold',
        size === 'sm' ? 'px-2.5 py-0.5 text-[0.68rem]' : 'px-3 py-1 text-xs',
        meta.chip,
        className,
      )}
    >
      {icon ?? <span className={clsx('h-1.5 w-1.5 rounded-full', meta.dot)} />}
      {meta.title}
    </span>
  );
}
