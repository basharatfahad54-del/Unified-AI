import { useMemo, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import {
  ArrowRight,
  Check,
  Copy,
  Download,
  Eraser,
  FileUp,
  LoaderCircle,
  ShieldCheck,
  Sparkles,
  WandSparkles,
  Zap,
} from 'lucide-react';
import { toast } from 'sonner';
import clsx from 'clsx';
import { downloadText, errorMessage, extractDocument, humanizeText } from '@/lib/api';
import { loadPreferences, resolveMode, type PreferredMode } from '@/lib/preferences';
import type { HumanizeOptions, HumanizeResponse, Style } from '@/types';
import PageHeader, { Pill } from '@/components/ui/PageHeader';
import GlassCard from '@/components/ui/GlassCard';
import StatTile from '@/components/ui/StatTile';

const SAMPLE = `Great question! In conclusion, it is important to delve into the comprehensive tapestry of modern AI systems. Moreover, this robust framework serves as a testament to innovation. Furthermore, it is worth noting that leveraging cutting-edge methodologies can facilitate a seamless user experience.`;

const MODES: Array<{ value: PreferredMode; label: string; blurb: string }> = [
  { value: 'auto', label: 'Automatic', blurb: 'Recommended for best results' },
  { value: 'standard', label: 'Standard', blurb: 'Fast and reliable' },
];

function buildDefaultOptions(): HumanizeOptions {
  const prefs = loadPreferences();
  return {
    intensity: prefs.defaultIntensity,
    style: prefs.defaultStyle,
    mode: resolveMode(prefs.defaultMode),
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
}

const STYLES: Array<{ value: Style; label: string }> = [
  { value: 'academic', label: 'Academic' },
  { value: 'professional', label: 'Professional' },
  { value: 'casual', label: 'Casual' },
  { value: 'conversational', label: 'Conversational' },
  { value: 'technical', label: 'Technical' },
  { value: 'neutral', label: 'Neutral' },
];

const PRIMARY_TOGGLES: Array<{ key: keyof HumanizeOptions; label: string; hint: string }> = [
  { key: 'preserve_meaning', label: 'Preserve meaning', hint: 'Keep the original claims intact' },
  { key: 'preserve_formatting', label: 'Preserve formatting', hint: 'Retain line breaks and structure' },
  { key: 'enable_synonyms', label: 'Synonym variation', hint: 'Swap repetitive wording' },
  { key: 'enable_ai_tell_scrubber', label: 'AI-tell scrubber', hint: 'Target staged AI phrasing' },
];

const ADVANCED_TOGGLES: Array<{ key: keyof HumanizeOptions; label: string; hint: string }> = [
  { key: 'enable_phrase_rewrite', label: 'Phrase rewrite', hint: 'Rebuild stock phrases' },
  { key: 'enable_contraction', label: 'Contractions', hint: 'Use natural contractions' },
  { key: 'enable_discourse_rotate', label: 'Discourse rotation', hint: 'Vary connective wording' },
  { key: 'enable_sentence_variation', label: 'Sentence variation', hint: 'Vary length and rhythm' },
  { key: 'enable_ngram_audit', label: 'N-gram audit', hint: 'Break repeated word runs' },
];

export default function Humanizer() {
  const [input, setInput] = useState('');
  const [output, setOutput] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<HumanizeResponse | null>(null);
  const [options, setOptions] = useState<HumanizeOptions>(() => buildDefaultOptions());
  const selectedMode: PreferredMode = options.mode === 'rule' ? 'standard' : 'auto';
  const [protectedText, setProtectedText] = useState('');
  const [compare, setCompare] = useState(false);
  const [advanced, setAdvanced] = useState(false);

  const inWords = useMemo(() => (input.trim() ? input.trim().split(/\s+/).length : 0), [input]);
  const outWords = useMemo(() => (output.trim() ? output.trim().split(/\s+/).length : 0), [output]);
  const activeMode = MODES.find((mode) => mode.value === selectedMode);

  function update<K extends keyof HumanizeOptions>(key: K, value: HumanizeOptions[K]) {
    setOptions((prev) => ({ ...prev, [key]: value }));
  }

  async function onHumanize() {
    if (!input.trim()) {
      toast.error('Add some text to humanize first.');
      return;
    }
    setLoading(true);
    try {
      const opts: HumanizeOptions = {
        ...options,
        protected_terms: protectedText
          .split(',')
          .map((term) => term.trim())
          .filter(Boolean),
      };
      const response = await humanizeText(input, opts);
      setResult(response);
      setOutput(response.humanized_text);
      toast.success('Draft rewritten with the humanization engine');
      response.warnings?.forEach((warning) => toast.warning(warning));
    } catch (error) {
      toast.error(errorMessage(error, 'Humanization failed'));
    } finally {
      setLoading(false);
    }
  }

  async function onUpload(file?: File | null) {
    if (!file) return;
    setLoading(true);
    try {
      const extracted = await extractDocument(file);
      setInput(extracted.text);
      toast.success(`Loaded ${extracted.word_count} words from ${extracted.filename}`);
      extracted.warnings?.forEach((warning) => toast.warning(warning));
    } catch (error) {
      toast.error(errorMessage(error, 'Document extraction failed'));
    } finally {
      setLoading(false);
    }
  }

  function copyOutput() {
    if (!output) return;
    navigator.clipboard.writeText(output);
    toast.success('Copied humanized text');
  }

  function downloadOutput(ext: 'txt' | 'md') {
    if (!output) return;
    downloadText(output, `humanized.${ext}`, ext === 'md' ? 'text/markdown;charset=utf-8' : undefined);
  }

  function clearAll() {
    setInput('');
    setOutput('');
    setResult(null);
    setCompare(false);
  }

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow="Writing Studio · 01"
        title="AI Humanizer"
        description="Rewrite rigid, AI-flavoured prose into natural, varied writing — with full control over meaning, tone, and intensity. Every result comes from the live backend engine."
        icon={WandSparkles}
        actions={
          <>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => {
                setInput(SAMPLE);
                toast.message('Sample passage loaded');
              }}
            >
              <Sparkles size={15} className="text-violet-300" /> Load sample
            </button>
            <button type="button" className="btn btn-ghost" onClick={clearAll}>
              <Eraser size={15} /> Clear
            </button>
          </>
        }
      >
        <div className="mt-4 flex flex-wrap gap-2">
          <Pill className="border-violet-400/25 bg-violet-500/10 text-violet-100">
            <span className="h-1.5 w-1.5 rounded-full bg-violet-300" /> {activeMode?.label}
          </Pill>
          <Pill className="border-cyan-400/25 bg-cyan-400/10 text-cyan-100">
            <ShieldCheck size={12} /> Meaning-preserving controls
          </Pill>
          <Pill>Intensity {options.intensity}</Pill>
        </div>
      </PageHeader>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_380px]">
        <div className="space-y-5">
          <div className="grid gap-5 lg:grid-cols-2">
            {/* ---------------------------------------------------------- source */}
            <GlassCard delay={0.05} className="relative flex flex-col overflow-hidden">
              {loading ? <div className="loading-sheen absolute inset-x-0 top-0 h-0.5" /> : null}
              <div className="mb-3 flex items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <span className="flex h-6 w-6 items-center justify-center rounded-md border border-violet-400/30 bg-violet-500/15 text-[0.66rem] font-bold text-violet-200">
                    01
                  </span>
                  <h2 className="text-sm font-semibold text-white">Source text</h2>
                </div>
                <span className="chip tabular-nums">{inWords} words</span>
              </div>

              <textarea
                value={input}
                onChange={(event) => setInput(event.target.value)}
                placeholder="Paste the passage you want to humanize…"
                className="editor min-h-[330px] flex-1"
                spellCheck
              />

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                <label className="btn btn-ghost cursor-pointer">
                  <FileUp size={15} className="text-cyan-300" /> Upload document
                  <input
                    type="file"
                    className="hidden"
                    accept=".txt,.md,.pdf,.docx"
                    onChange={(event) => onUpload(event.target.files?.[0])}
                  />
                </label>
                <span className="text-[0.68rem] text-[var(--faint)]">
                  {input.length.toLocaleString()} characters · TXT, MD, PDF, DOCX
                </span>
              </div>
            </GlassCard>

            {/* ---------------------------------------------------------- output */}
            <GlassCard delay={0.1} className="relative flex flex-col overflow-hidden">
              {loading ? <div className="loading-sheen absolute inset-x-0 top-0 h-0.5" /> : null}
              <div className="mb-3 flex items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <span className="flex h-6 w-6 items-center justify-center rounded-md border border-cyan-400/30 bg-cyan-400/10 text-[0.66rem] font-bold text-cyan-200">
                    02
                  </span>
                  <h2 className="text-sm font-semibold text-white">Humanized draft</h2>
                </div>
                <span
                  className={clsx(
                    'chip tabular-nums',
                    output ? 'border-emerald-400/25 bg-emerald-500/10 text-emerald-200' : '',
                  )}
                >
                  {outWords} words
                </span>
              </div>

              {output ? (
                <textarea
                  value={output}
                  onChange={(event) => setOutput(event.target.value)}
                  className="editor min-h-[330px] flex-1"
                  spellCheck
                />
              ) : (
                <div className="flex min-h-[330px] flex-1 flex-col items-center justify-center gap-4 rounded-2xl border border-dashed border-[var(--border)] bg-black/15 px-6 text-center">
                  <div className="relative flex h-14 w-14 items-center justify-center rounded-2xl border border-violet-400/25 bg-gradient-to-br from-violet-500/25 to-cyan-400/10 text-violet-200">
                    <Sparkles size={22} />
                  </div>
                  <div>
                    <p className="text-sm font-medium text-[var(--text)]">Your rewritten draft appears here</p>
                    <p className="mt-1 text-[0.75rem] leading-relaxed text-[var(--faint)]">
                      Configure the engine on the right, then run humanization. Output stays editable before you export.
                    </p>
                  </div>
                </div>
              )}

              <div className="mt-3 flex flex-wrap items-center gap-2">
                <button type="button" className="btn btn-ghost" onClick={copyOutput} disabled={!output}>
                  <Copy size={15} /> Copy
                </button>
                <button type="button" className="btn btn-ghost" onClick={() => downloadOutput('txt')} disabled={!output}>
                  <Download size={15} /> TXT
                </button>
                <button type="button" className="btn btn-ghost" onClick={() => downloadOutput('md')} disabled={!output}>
                  <Download size={15} /> Markdown
                </button>
                {input && output ? (
                  <span className="ml-auto text-[0.68rem] text-[var(--faint)]">
                    {outWords - inWords >= 0 ? '+' : ''}
                    {outWords - inWords} words
                  </span>
                ) : null}
              </div>
            </GlassCard>
          </div>

          <AnimatePresence>
            {result ? (
              <motion.div
                key="result"
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.35 }}
              >
                <GlassCard className="space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="eyebrow">Run telemetry</div>
                      <h2 className="mt-1 text-lg font-semibold text-white">Latest humanization</h2>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="chip border-emerald-400/25 bg-emerald-500/10 text-emerald-200">
                        <Check size={12} /> {result.mode_used === 'rule' ? 'Standard' : result.mode_used === 'hybrid' ? 'Automatic' : 'Completed'} mode
                      </span>
                      <button
                        type="button"
                        onClick={() => setCompare((value) => !value)}
                        className={clsx('btn btn-ghost', compare && 'border-violet-400/40 text-violet-100')}
                      >
                        Compare
                      </button>
                    </div>
                  </div>

                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    <StatTile
                      label="Modifications"
                      value={result.modifications_count}
                      hint="Tracked rewrite operations"
                      icon={Zap}
                      accent="violet"
                    />
                    <StatTile
                      label="Words in"
                      value={result.word_count_original}
                      hint="Original submission"
                      icon={FileUp}
                      accent="cyan"
                    />
                    <StatTile
                      label="Words out"
                      value={result.word_count_humanized}
                      hint="Humanized output"
                      icon={WandSparkles}
                      accent="emerald"
                    />
                    <StatTile
                      label="Improvements applied"
                      value={result.applied_stages.length}
                      hint={result.applied_stages.length ? 'Processing steps completed' : 'No changes needed'}
                      icon={ShieldCheck}
                      accent="amber"
                    />
                  </div>

                  {result.warnings?.length ? (
                    <div className="rounded-xl border border-amber-400/25 bg-amber-500/10 p-4 text-[0.78rem] leading-relaxed text-amber-100">
                      {result.warnings.join(' ')}
                    </div>
                  ) : null}

                  <AnimatePresence initial={false}>
                    {compare ? (
                      <motion.div
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: 'auto' }}
                        exit={{ opacity: 0, height: 0 }}
                        className="overflow-hidden"
                      >
                        <div className="grid gap-3 pt-1 md:grid-cols-2">
                          <div className="rounded-xl border border-[var(--border)] bg-black/20 p-4">
                            <div className="mb-2 text-[0.65rem] font-semibold uppercase tracking-[0.18em] text-[var(--faint)]">
                              Original
                            </div>
                            <p className="whitespace-pre-wrap text-[0.8rem] leading-relaxed text-[var(--muted)]">
                              {result.original_text}
                            </p>
                          </div>
                          <div className="rounded-xl border border-violet-400/20 bg-violet-500/[0.06] p-4">
                            <div className="mb-2 text-[0.65rem] font-semibold uppercase tracking-[0.18em] text-violet-300">
                              Humanized
                            </div>
                            <p className="whitespace-pre-wrap text-[0.8rem] leading-relaxed text-[var(--text)]">
                              {result.humanized_text}
                            </p>
                          </div>
                        </div>
                      </motion.div>
                    ) : null}
                  </AnimatePresence>
                </GlassCard>
              </motion.div>
            ) : null}
          </AnimatePresence>
        </div>

        {/* ------------------------------------------------------------ controls */}
        <aside className="space-y-5">
          <GlassCard delay={0.15} className="p-5">
            <div className="flex items-center justify-between">
              <div>
                <div className="eyebrow">Engine</div>
                <h2 className="mt-1 text-sm font-semibold text-white">Humanization settings</h2>
              </div>
              <span className="chip">{activeMode?.label}</span>
            </div>

            <div className="mt-5 space-y-5">
              <div>
                <div className="mb-2 flex items-center justify-between text-[0.72rem] text-[var(--muted)]">
                  <span className="font-medium">Processing mode</span>
                  <span className="text-[var(--faint)]">{activeMode?.blurb}</span>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  {MODES.map((mode) => {
                    const active = selectedMode === mode.value;
                    return (
                      <button
                        key={mode.value}
                        type="button"
                        onClick={() => update('mode', resolveMode(mode.value))}
                        className={clsx(
                          'rounded-xl border p-3 text-left transition',
                          active
                            ? 'border-violet-400/50 bg-gradient-to-br from-violet-500/20 to-cyan-400/5 shadow-[0_0_30px_-16px_rgba(139,92,246,1)]'
                            : 'border-[var(--border)] bg-black/20 hover:border-[var(--border-strong)] hover:bg-white/[0.04]',
                        )}
                      >
                        <div className="flex items-center gap-2 text-[0.78rem] font-medium text-white">
                          <span
                            className={clsx(
                              'h-1.5 w-1.5 rounded-full',
                              active ? 'bg-violet-300 shadow-[0_0_8px_rgba(167,139,250,0.9)]' : 'bg-white/25',
                            )}
                          />
                          {mode.label}
                        </div>
                        <div className="mt-1 pl-3.5 text-[0.64rem] text-[var(--faint)]">{mode.blurb}</div>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <div className="mb-2 text-[0.72rem] font-medium text-[var(--muted)]">Writing style</div>
                <div className="flex flex-wrap gap-1.5">
                  {STYLES.map((style) => {
                    const active = options.style === style.value;
                    return (
                      <button
                        key={style.value}
                        type="button"
                        onClick={() => update('style', style.value)}
                        className={clsx(
                          'rounded-lg border px-2.5 py-1.5 text-[0.72rem] font-medium transition',
                          active
                            ? 'border-violet-400/50 bg-violet-500/20 text-violet-100'
                            : 'border-[var(--border)] bg-black/20 text-[var(--muted)] hover:border-[var(--border-strong)] hover:text-white',
                        )}
                      >
                        {style.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <div className="mb-2 flex items-center justify-between">
                  <span className="text-[0.72rem] font-medium text-[var(--muted)]">Rewrite intensity</span>
                  <span className="rounded-md border border-violet-400/30 bg-violet-500/15 px-2 py-0.5 text-[0.7rem] font-semibold tabular-nums text-violet-100">
                    {options.intensity}
                  </span>
                </div>
                <input
                  type="range"
                  min={10}
                  max={100}
                  step={5}
                  value={options.intensity}
                  onChange={(event) => update('intensity', Number(event.target.value))}
                  className="range-neon"
                />
                <div className="mt-1.5 flex justify-between text-[0.62rem] uppercase tracking-wider text-[var(--faint)]">
                  <span>Subtle</span>
                  <span>Balanced</span>
                  <span>Aggressive</span>
                </div>
              </div>

              <div>
                <label className="mb-1.5 block text-[0.72rem] font-medium text-[var(--muted)]">
                  Protected terms
                </label>
                <input
                  value={protectedText}
                  onChange={(event) => setProtectedText(event.target.value)}
                  placeholder="ResNet-50, GDPR, API…"
                  className="field"
                />
                <p className="mt-1.5 text-[0.64rem] text-[var(--faint)]">
                  Comma-separated terms the engine should never rewrite.
                </p>
              </div>

              <div className="space-y-1.5">
                {PRIMARY_TOGGLES.map((toggle) => (
                  <ToggleRow
                    key={toggle.key}
                    label={toggle.label}
                    hint={toggle.hint}
                    checked={Boolean(options[toggle.key])}
                    onChange={(value) => update(toggle.key, value as never)}
                  />
                ))}
              </div>

              <div className="rounded-xl border border-[var(--border)] bg-black/20">
                <button
                  type="button"
                  onClick={() => setAdvanced((value) => !value)}
                  className="flex w-full items-center justify-between px-3 py-2.5 text-[0.72rem] font-medium text-[var(--muted)] transition hover:text-white"
                >
                  Advanced controls
                  <span className={clsx('transition-transform', advanced && 'rotate-180')}>▾</span>
                </button>
                <AnimatePresence initial={false}>
                  {advanced ? (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: 'auto', opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      className="overflow-hidden"
                    >
                      <div className="space-y-1.5 px-2 pb-2">
                        {ADVANCED_TOGGLES.map((toggle) => (
                          <ToggleRow
                            key={toggle.key}
                            label={toggle.label}
                            hint={toggle.hint}
                            checked={Boolean(options[toggle.key])}
                            onChange={(value) => update(toggle.key, value as never)}
                          />
                        ))}
                      </div>
                    </motion.div>
                  ) : null}
                </AnimatePresence>
              </div>

              <button
                type="button"
                onClick={onHumanize}
                disabled={loading}
                className="btn btn-primary w-full py-3.5 text-[0.88rem]"
              >
                {loading ? (
                  <>
                    <LoaderCircle size={17} className="animate-spin" /> Humanizing…
                  </>
                ) : (
                  <>
                    <WandSparkles size={17} /> Humanize text <ArrowRight size={16} />
                  </>
                )}
              </button>

              <p className="text-center text-[0.64rem] leading-relaxed text-[var(--faint)]">
                Rewrites tracked AI-tell patterns. It does not guarantee a specific detector result.
              </p>
            </div>
          </GlassCard>
        </aside>
      </div>
    </div>
  );
}

function ToggleRow({
  label,
  hint,
  checked,
  onChange,
}: {
  label: string;
  hint: string;
  checked: boolean;
  onChange: (value: boolean) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => onChange(!checked)}
      aria-pressed={checked}
      className="flex w-full items-center justify-between gap-3 rounded-lg px-2 py-1.5 text-left transition hover:bg-white/[0.04]"
    >
      <span className="min-w-0">
        <span className="block truncate text-[0.76rem] font-medium text-[var(--text)]">{label}</span>
        <span className="block truncate text-[0.64rem] text-[var(--faint)]">{hint}</span>
      </span>
      <span className="switch" data-on={checked} />
    </button>
  );
}
