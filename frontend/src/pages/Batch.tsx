import { useState } from 'react';
import { Download, Layers, LoaderCircle, Play, Sparkles, Trash, Upload } from 'lucide-react';
import { toast } from 'sonner';
import clsx from 'clsx';
import { downloadText, errorMessage, extractDocument, humanizeText } from '@/lib/api';
import type { HumanizeOptions, Mode, Style } from '@/types';
import PageHeader, { Pill } from '@/components/ui/PageHeader';
import GlassCard from '@/components/ui/GlassCard';

type Item = {
  id: string;
  name: string;
  status: 'queued' | 'processing' | 'done' | 'error';
  input: string;
  output?: string;
  error?: string;
  words?: number;
};

const STATUS_STYLE: Record<Item['status'], string> = {
  queued: 'border-slate-400/25 bg-slate-500/10 text-slate-200',
  processing: 'border-violet-400/30 bg-violet-500/15 text-violet-100',
  done: 'border-emerald-400/30 bg-emerald-500/10 text-emerald-200',
  error: 'border-rose-400/30 bg-rose-500/10 text-rose-200',
};

export default function BatchPage() {
  const [items, setItems] = useState<Item[]>([]);
  const [running, setRunning] = useState(false);
  const [mode, setMode] = useState<Mode>('rule');
  const [style, setStyle] = useState<Style>('professional');
  const [intensity, setIntensity] = useState(70);

  async function onFiles(files: FileList | null) {
    if (!files?.length) return;
    const next: Item[] = [];
    for (const file of Array.from(files)) {
      try {
        const extracted = await extractDocument(file);
        next.push({
          id: crypto.randomUUID(),
          name: file.name,
          status: 'queued',
          input: extracted.text,
          words: extracted.word_count,
        });
      } catch (error) {
        next.push({
          id: crypto.randomUUID(),
          name: file.name,
          status: 'error',
          input: '',
          error: errorMessage(error, 'Extraction failed'),
        });
      }
    }
    setItems((prev) => [...prev, ...next]);
    toast.success(`${next.length} file(s) added to the queue`);
  }

  async function run() {
    if (!items.some((item) => item.status === 'queued' && item.input.trim())) {
      toast.error('No queued items to process.');
      return;
    }
    setRunning(true);
    const opts: HumanizeOptions = {
      intensity,
      style,
      mode,
      preserve_meaning: true,
      preserve_formatting: true,
      enable_synonyms: true,
      enable_phrase_rewrite: true,
      enable_ai_tell_scrubber: true,
      enable_contraction: true,
      enable_discourse_rotate: true,
      enable_sentence_variation: true,
      enable_ngram_audit: true,
      protected_terms: [],
      seed: null,
    };
    for (const item of items) {
      if (item.status !== 'queued' || !item.input.trim()) continue;
      setItems((prev) => prev.map((entry) => (entry.id === item.id ? { ...entry, status: 'processing' } : entry)));
      try {
        const response = await humanizeText(item.input, opts);
        setItems((prev) =>
          prev.map((entry) =>
            entry.id === item.id ? { ...entry, status: 'done', output: response.humanized_text } : entry,
          ),
        );
      } catch (error) {
        setItems((prev) =>
          prev.map((entry) =>
            entry.id === item.id
              ? { ...entry, status: 'error', error: errorMessage(error, 'Humanization failed') }
              : entry,
          ),
        );
      }
    }
    setRunning(false);
    toast.success('Batch processing finished');
  }

  function downloadAll() {
    const done = items.filter((item) => item.output);
    if (!done.length) {
      toast.error('No completed outputs to download.');
      return;
    }
    for (const item of done) {
      downloadText(item.output!, item.name.replace(/\.[^.]+$/, '') + '.humanized.txt');
    }
  }

  const doneCount = items.filter((item) => item.status === 'done').length;
  const queuedCount = items.filter((item) => item.status === 'queued').length;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Utilities"
        title="Batch processing"
        description="Queue multiple documents, extract their text, and humanize them sequentially with one shared configuration."
        icon={Layers}
        actions={
          <button type="button" className="btn btn-ghost" onClick={() => setItems([])}>
            <Trash size={15} /> Clear queue
          </button>
        }
      >
        <div className="mt-4 flex flex-wrap gap-2">
          <Pill>{items.length} files queued</Pill>
          <Pill className="border-emerald-400/25 bg-emerald-500/10 text-emerald-200">{doneCount} completed</Pill>
          {queuedCount ? <Pill className="border-violet-400/25 bg-violet-500/10 text-violet-100">{queuedCount} waiting</Pill> : null}
        </div>
      </PageHeader>

      <GlassCard className="space-y-4">
        <div className="grid gap-4 md:grid-cols-4">
          <div>
            <label className="mb-1.5 block text-[0.7rem] font-medium text-[var(--muted)]">Mode</label>
            <select value={mode} onChange={(event) => setMode(event.target.value as Mode)} className="field">
              <option value="rule">Rule engine</option>
              <option value="hybrid">Hybrid</option>
              <option value="llm">LLM</option>
              <option value="local_model">Local model</option>
            </select>
          </div>
          <div>
            <label className="mb-1.5 block text-[0.7rem] font-medium text-[var(--muted)]">Style</label>
            <select value={style} onChange={(event) => setStyle(event.target.value as Style)} className="field">
              {['academic', 'professional', 'casual', 'conversational', 'technical', 'neutral'].map((value) => (
                <option key={value} value={value}>
                  {value.charAt(0).toUpperCase() + value.slice(1)}
                </option>
              ))}
            </select>
          </div>
          <div>
            <div className="mb-2 flex items-center justify-between text-[0.7rem] font-medium text-[var(--muted)]">
              <span>Intensity</span>
              <span className="text-violet-200">{intensity}</span>
            </div>
            <input
              type="range"
              min={10}
              max={100}
              step={5}
              value={intensity}
              onChange={(event) => setIntensity(Number(event.target.value))}
              className="range-neon"
            />
          </div>
          <div className="flex items-end">
            <label className="btn btn-ghost w-full cursor-pointer">
              <Upload size={15} className="text-cyan-300" /> Add files
              <input
                type="file"
                multiple
                className="hidden"
                accept=".txt,.md,.pdf,.docx"
                onChange={(event) => onFiles(event.target.files)}
              />
            </label>
          </div>
        </div>

        <div className="flex flex-wrap gap-2 border-t border-[var(--border)] pt-4">
          <button type="button" onClick={run} disabled={running} className="btn btn-primary">
            {running ? <LoaderCircle size={16} className="animate-spin" /> : <Play size={16} />}
            {running ? 'Processing queue…' : 'Process queue'}
          </button>
          <button type="button" onClick={downloadAll} className="btn btn-ghost">
            <Download size={16} /> Download completed
          </button>
          <span className="ml-auto flex items-center gap-1.5 self-center text-[0.68rem] text-[var(--faint)]">
            <Sparkles size={12} className="text-violet-300" /> Files are processed one at a time
          </span>
        </div>
      </GlassCard>

      <GlassCard padded={false} className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="border-b border-[var(--border)] bg-white/[0.03] text-left text-[0.66rem] uppercase tracking-[0.16em] text-[var(--faint)]">
              <tr>
                <th className="px-4 py-3 font-semibold">File</th>
                <th className="px-4 py-3 font-semibold">Words</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold">Output</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id} className="border-b border-[var(--border)] last:border-0">
                  <td className="max-w-[280px] truncate px-4 py-3 font-medium text-[var(--text)]">{item.name}</td>
                  <td className="px-4 py-3 tabular-nums text-[var(--muted)]">{item.words ?? '—'}</td>
                  <td className="px-4 py-3">
                    <span className={clsx('inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[0.68rem] font-semibold', STATUS_STYLE[item.status])}>
                      {item.status === 'processing' ? <LoaderCircle size={11} className="animate-spin" /> : <span className="h-1 w-1 rounded-full bg-current" />}
                      {item.status}
                    </span>
                    {item.error ? <div className="mt-1 text-[0.7rem] text-rose-300">{item.error}</div> : null}
                  </td>
                  <td className="px-4 py-3">
                    {item.output ? (
                      <button
                        type="button"
                        onClick={() => downloadText(item.output!, item.name.replace(/\.[^.]+$/, '') + '.humanized.txt')}
                        className="inline-flex items-center gap-1.5 text-[0.76rem] font-medium text-violet-300 transition hover:text-violet-200"
                      >
                        <Download size={13} /> Download
                      </button>
                    ) : (
                      <span className="text-[var(--faint)]">—</span>
                    )}
                  </td>
                </tr>
              ))}
              {!items.length ? (
                <tr>
                  <td colSpan={4} className="px-4 py-14 text-center">
                    <div className="mx-auto flex max-w-xs flex-col items-center gap-3">
                      <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-[var(--border)] bg-white/[0.03] text-[var(--muted)]">
                        <Layers size={20} />
                      </div>
                      <p className="text-sm text-[var(--muted)]">No files in the queue.</p>
                      <p className="text-[0.72rem] text-[var(--faint)]">
                        Add TXT, MD, PDF, or DOCX files to get started.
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
