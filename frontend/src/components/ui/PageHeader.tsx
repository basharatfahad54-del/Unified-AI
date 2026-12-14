import clsx from 'clsx';
import type { LucideIcon } from 'lucide-react';

interface PageHeaderProps {
  eyebrow: string;
  title: string;
  description: string;
  icon: LucideIcon;
  children?: React.ReactNode;
  actions?: React.ReactNode;
}

export default function PageHeader({ eyebrow, title, description, icon: Icon, children, actions }: PageHeaderProps) {
  return (
    <div className="relative flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
      <div className="relative max-w-2xl">
        <div className="mb-3 flex items-center gap-3">
          <div className="relative flex h-11 w-11 items-center justify-center rounded-2xl border border-white/10 bg-gradient-to-br from-violet-500/30 via-indigo-500/20 to-cyan-400/20 text-violet-200 shadow-[0_0_40px_-12px_rgba(139,92,246,0.9)]">
            <Icon size={20} />
          </div>
          <span className="eyebrow">{eyebrow}</span>
        </div>
        <h1 className="text-3xl font-semibold tracking-tight sm:text-[2.35rem] sm:leading-[1.1]">
          <span className="text-gradient">{title}</span>
        </h1>
        <p className="mt-3 max-w-xl text-sm leading-relaxed text-[var(--muted)]">{description}</p>
        {children}
      </div>
      {actions ? <div className="flex flex-wrap items-center gap-2">{actions}</div> : null}
    </div>
  );
}

export function Pill({ children, className }: { children: React.ReactNode; className?: string }) {
  return <span className={clsx('chip', className)}>{children}</span>;
}
