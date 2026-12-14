import { useEffect, useState } from 'react';
import { Clock, RefreshCw, Trash } from 'lucide-react';
import { toast } from 'sonner';
import clsx from 'clsx';
import { deleteHistoryItem, errorMessage, getHistory } from '@/lib/api';
import type { HistoryItem } from '@/types';
import PageHeader, { Pill } from '@/components/ui/PageHeader';
import GlassCard from '@/components/ui/GlassCard';

const OP_STYLE: Record<string, string> = {
  humanize: 'border-violet-400/25 bg-violet-500/10 text-violet-200',
  detect: 'border-cyan-400/25 bg-cyan-400/10 text-cyan-200',
  detect_document: 'border-cyan-400/25 bg-cyan-400/10 text-cyan-200',
  extract: 'border-sky-400/25 bg-sky-500/10 text-sky-200',
  report: 'border-emerald-400/25 bg-emerald-500/10 text-emerald-200',
  batch_humanize: 'border-amber-400/25 bg-amber-500/10 text-amber-100',
};

export default function HistoryPage() {
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(false);

  async function load() {
    setLoading(true);
    try {
      setItems(await getHistory());
    } catch (error) {
      toast.error(errorMessage(error, 'Failed to load history'));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function del(id: string) {
    try {
      await deleteHistoryItem(id);
      setItems((current) => current.filter((item) => item.id !== id));
      toast.success('History entry deleted');
    } catch (error) {
      toast.error(errorMessage(error, 'Delete failed'));
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Utilities"
        title="History"
        description="Operations stored by the backend in local SQLite — humanization runs, detections, extractions, and generated reports."
        icon={Clock}
        actions={
          <button type="button" className="btn btn-ghost" onClick={load} disabled={loading}>
            <RefreshCw size={15} className={loading ? 'animate-spin' : ''} /> Refresh
          </button>
        }
      >
        <div className="mt-4 flex flex-wrap gap-2">
          <Pill>{items.length} records</Pill>
          <Pill className="border-emerald-400/25 bg-emerald-500/10 text-emerald-200">Stored locally</Pill>
        </div>
      </PageHeader>

      <GlassCard padded={false} className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="border-b border-[var(--border)] bg-white/[0.03] text-left text-[0.66rem] uppercase tracking-[0.16em] text-[var(--faint)]">
              <tr>
                <th className="px-4 py-3 font-semibold">Time</th>
                <th className="px-4 py-3 font-semibold">Operation</th>
                <th className="px-4 py-3 font-semibold">File</th>
                <th className="px-4 py-3 font-semibold">Mode / style</th>
                <th className="px-4 py-3 font-semibold">Words</th>
                <th className="px-4 py-3 font-semibold">Summary</th>
                <th className="px-4 py-3 font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id} className="border-b border-[var(--border)] align-top last:border-0 hover:bg-white/[0.02]">
                  <td className="whitespace-nowrap px-4 py-3 text-[0.76rem] text-[var(--muted)]">
                    {new Date(item.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={clsx(
                        'inline-flex rounded-full border px-2.5 py-1 text-[0.66rem] font-semibold',
                        OP_STYLE[item.operation_type] || 'border-slate-400/25 bg-slate-500/10 text-slate-200',
                      )}
                    >
                      {item.operation_type.replace(/_/g, ' ')}
                    </span>
                  </td>
                  <td className="max-w-[200px] truncate px-4 py-3 text-[0.78rem] text-[var(--text)]">
                    {item.filename || '—'}
                  </td>
                  <td className="px-4 py-3 text-[0.74rem] text-[var(--muted)]">
                    {[item.mode, item.style].filter(Boolean).join(' / ') || '—'}
                  </td>
                  <td className="px-4 py-3 tabular-nums text-[var(--muted)]">{item.word_count}</td>
                  <td className="max-w-[240px] truncate px-4 py-3 text-[0.74rem] text-[var(--muted)]">
                    {item.summary || '—'}
                  </td>
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      onClick={() => del(item.id)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border)] px-2.5 py-1.5 text-[0.7rem] text-[var(--muted)] transition hover:border-rose-400/40 hover:bg-rose-500/10 hover:text-rose-200"
                    >
                      <Trash size={13} /> Delete
                    </button>
                  </td>
                </tr>
              ))}
              {!items.length ? (
                <tr>
                  <td colSpan={7} className="px-4 py-16 text-center">
                    <div className="mx-auto flex max-w-xs flex-col items-center gap-3">
                      <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-[var(--border)] bg-white/[0.03] text-[var(--muted)]">
                        <Clock size={20} />
                      </div>
                      <p className="text-sm text-[var(--muted)]">{loading ? 'Loading history…' : 'No history yet.'}</p>
                      <p className="text-[0.72rem] text-[var(--faint)]">
                        Humanize or analyze a document to create the first record.
                      </p>
                    </div>
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}
