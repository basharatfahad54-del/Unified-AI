import { useEffect, useMemo, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import {
  ArrowRight,
  Braces,
  ChartColumn,
  ChevronLeft,
  ChevronRight,
  CircleCheck,
  Download,
  Eraser,
  FileText,
  FileUp,
  Gauge,
  Highlighter,
  Info,
  LoaderCircle,
  ScanLine,
  ScanSearch,
  ShieldCheck,
  ShieldExclamationPoint,
  Sparkles,
} from 'lucide-react';
import { toast } from 'sonner';
import clsx from 'clsx';
import { detectDocument, detectText, downloadBlob, errorMessage, extractDocument, generateReport } from '@/lib/api';
import type { DetectionLabel, DetectionResponse } from '@/types';
import { CLASSIFICATION_META, LABEL_META, LABEL_ORDER, formatTimestamp, makeReportId, pct } from '@/lib/detection';
import PageHeader, { Pill } from '@/components/ui/PageHeader';
import GlassCard from '@/components/ui/GlassCard';
import StatTile from '@/components/ui/StatTile';
import ScoreRing from '@/components/ui/ScoreRing';
import Legend from '@/components/detection/Legend';
import HighlightedText from '@/components/detection/HighlightedText';
import { ParagraphCard, SentenceCard } from '@/components/detection/AnalysisCards';
import SignalBreakdown from '@/components/detection/SignalBreakdown';
import TechnicalAnalysis from '@/components/detection/TechnicalAnalysis';

const SAMPLE = `In conclusion, it is important to delve into this robust framework. Moreover, this comprehensive solution serves as a testament to innovation. Furthermore, it is worth noting that experts say this game-changing approach will transform the landscape. Additionally, organizations must leverage cutting-edge methodologies to facilitate a seamless user experience. This approach is not only efficient but also scalable.`;

type TabKey = 'sentences' | 'paragraphs' | 'signals' | 'technical';

const RING_COLORS: Record<DetectionLabel, { from: string; to: string }> = {
  strong_ai: { from: '#fb7185', to: '#f43f5e' },
  mixed: { from: '#fbbf24', to: '#f59e0b' },
  weak_ai: { from: '#60a5fa', to: '#3b82f6' },
  human_like: { from: '#34d399', to: '#10b981' },
};

export default function Detector() {
  const [text, setText] = useState('');
  const [filename, setFilename] = useState('pasted-text.txt');
  const [loading, setLoading] = useState(false);
  const [reportLoading, setReportLoading] = useState(false);
  const [result, setResult] = useState<DetectionResponse | null>(null);
  const [reportId, setReportId] = useState('');
  const [selected, setSelected] = useState<number | null>(null);
  const [scrollNonce, setScrollNonce] = useState(0);
  const [tab, setTab] = useState<TabKey>('sentences');
  const [filter, setFilter] = useState<DetectionLabel | 'all'>('all');
  const reduce = useReducedMotion();

  const words = useMemo(() => (text.trim() ? text.trim().split(/\s+/).length : 0), [text]);
  const sentences = result?.sentence_analysis || [];
  const paragraphs = result?.paragraph_analysis || [];
  const sourceText = result?.source_text || text;
  const selectedSentence = selected === null ? null : sentences.find((sentence) => sentence.index === selected) || null;
  const dirty = Boolean(result && text !== result.source_text);
  const classMeta = result ? CLASSIFICATION_META[result.classification] : null;
  const ring = classMeta ? RING_COLORS[classMeta.label] : RING_COLORS.human_like;
  const counts = result?.sentence_label_distribution || {};
  const percentages = result?.sentence_label_percentages || {};

  const filteredSentences = useMemo(() => {
    if (filter === 'all') return sentences;
    return sentences.filter((sentence) => sentence.label === filter);
  }, [sentences, filter]);

  const topSentences = useMemo(
    () => [...sentences].sort((a, b) => b.ai_likelihood - a.ai_likelihood).slice(0, 3),
    [sentences],
  );

  useEffect(() => {
    if (scrollNonce === 0 || selected === null) return;
    const node = document.getElementById(`hl-sentence-${selected}`);
    node?.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'center' });
  }, [scrollNonce, selected, reduce]);

  function selectFromList(index: number) {
    setSelected(index);
    setScrollNonce((value) => value + 1);
  }

  function applyResult(response: DetectionResponse, nextFilename?: string) {
    setResult(response);
    setText(response.source_text || text);
    if (nextFilename) setFilename(nextFilename);
    setReportId(makeReportId());
    setSelected(null);
    setFilter('all');
    setTab('sentences');
  }

  async function analyze() {
    if (!text.trim()) {
      toast.error('Paste or load a document to analyze.');
      return;
    }
    setLoading(true);
    try {
      const response = await detectText(text, true);
      applyResult(response, filename);
      toast.success('Analysis complete');
    } catch (error) {
      toast.error(errorMessage(error, 'Analysis failed'));
    } finally {
      setLoading(false);
    }
  }

  async function onUpload(file?: File | null, analyzeFile = false) {
    if (!file) return;
    setLoading(true);
    try {
      if (analyzeFile) {
        const response = await detectDocument(file);
        applyResult(response, file.name);
        toast.success(`Analyzed ${file.name}`);
      } else {
        const extracted = await extractDocument(file);
        setText(extracted.text);
        setFilename(extracted.filename);
        setResult(null);
        setSelected(null);
        toast.success(`Loaded ${extracted.word_count} words from ${extracted.filename}`);
        extracted.warnings?.forEach((warning) => toast.warning(warning));
      }
    } catch (error) {
      toast.error(errorMessage(error, analyzeFile ? 'Document analysis failed' : 'Upload failed'));
    } finally {
      setLoading(false);
    }
  }

  async function downloadReport() {
    if (!result) return;
    setReportLoading(true);
    try {
      const id = reportId || makeReportId();
      if (!reportId) setReportId(id);
      const blob = await generateReport({
        title: 'AI Writing Analysis Report',
        filename,
        text: result.source_text || text,
        detection: result,
        report_id: id,
        analyzed_at: result.analyzed_at,
      });
      downloadBlob(blob, `AI-Detection-Report-${id}.pdf`);
      toast.success('PDF report downloaded');
    } catch (error) {
      toast.error(errorMessage(error, 'Report generation failed'));
    } finally {
      setReportLoading(false);
    }
  }

  function clearAll() {
    setText('');
    setResult(null);
    setSelected(null);
    setReportId('');
    setFilter('all');
    setTab('sentences');
    setFilename('pasted-text.txt');
  }

  function navigateSentence(direction: -1 | 1) {
    if (selected === null) {
      if (sentences.length) {
        setSelected(sentences[0].index);
        setScrollNonce((value) => value + 1);
      }
      return;
    }
    const next = selected + direction;
    if (next < 0 || next >= sentences.length) return;
    setSelected(next);
    setScrollNonce((value) => value + 1);
  }

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow="Writing Studio · 02"
        title="AI Content Detector"
        description="Inspect heuristic AI-writing signals at document, paragraph, and sentence level. Every score, excerpt, and metric comes from the live analyzer — the same normalized analysis that powers the PDF report."
        icon={ScanSearch}
        actions={
          result ? (
            <>
              <button type="button" className="btn btn-ghost" onClick={clearAll}>
                <Eraser size={15} /> New analysis
              </button>
              <button
                type="button"
                className="btn btn-primary"
                onClick={downloadReport}
                disabled={reportLoading}
              >
                {reportLoading ? <LoaderCircle size={16} className="animate-spin" /> : <Download size={16} />}
                {reportLoading ? 'Building PDF…' : 'Download PDF report'}
              </button>
            </>
          ) : null
        }
      >
        <div className="mt-4 flex flex-wrap gap-2">
          <Pill className="border-amber-400/25 bg-amber-500/10 text-amber-100">
            <ShieldExclamationPoint size={12} /> Heuristic, not authorship proof
          </Pill>
          {result ? (
            <>
              <Pill>
                <FileText size={12} /> {filename}
              </Pill>
              <Pill className="tabular-nums">{result.word_count.toLocaleString()} words</Pill>
              <Pill>
                <ScanLine size={12} /> {formatTimestamp(result.analyzed_at)}
              </Pill>
            </>
          ) : (
            <Pill>
              <Braces size={12} /> Sentence + paragraph offsets
            </Pill>
          )}
        </div>
      </PageHeader>

      <div className="glass relative overflow-hidden rounded-2xl border-amber-400/20 bg-amber-500/[0.04] px-4 py-3.5">
        <div className="flex items-start gap-3">
          <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-amber-400/25 bg-amber-500/10 text-amber-200">
            <ShieldExclamationPoint size={16} />
          </div>
          <p className="text-[0.76rem] leading-relaxed text-amber-100/80">
            <span className="font-semibold text-amber-100">Read results as review signals.</span> This detector measures
            tracked writing patterns. Formal, repetitive, or template-like human writing can trigger false positives,
            and edited or carefully prompted AI text can trigger false negatives. It is not a definitive authorship
            determination.
          </p>
        </div>
      </div>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,0.92fr)_minmax(0,1.08fr)]">
        {/* ------------------------------------------------------------- input */}
        <GlassCard delay={0.05} className="relative overflow-hidden">
          {loading ? <div className="loading-sheen absolute inset-x-0 top-0 h-0.5" /> : null}
          <div className="mb-3 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <span className="flex h-6 w-6 items-center justify-center rounded-md border border-violet-400/30 bg-violet-500/15 text-[0.66rem] font-bold text-violet-200">
                01
              </span>
              <h2 className="text-sm font-semibold text-white">Source document</h2>
            </div>
            <span className="chip tabular-nums">
              {words} words · {text.length} chars
            </span>
          </div>

          <textarea
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="Paste the text or document you want to analyze…"
            className="editor min-h-[300px]"
            spellCheck
          />

          {dirty ? (
            <div className="mt-3 rounded-xl border border-amber-400/25 bg-amber-500/10 px-3 py-2 text-[0.72rem] leading-relaxed text-amber-100/90">
              The source text has changed since this analysis. Re-run the analyzer to refresh the results and the PDF.
            </div>
          ) : null}

          <div className="mt-3 flex flex-wrap items-center gap-2">
            <button type="button" className="btn btn-primary" onClick={analyze} disabled={loading}>
              {loading ? <LoaderCircle size={16} className="animate-spin" /> : <ScanSearch size={16} />}
              {loading ? 'Analyzing…' : 'Analyze text'}
              <ArrowRight size={14} />
            </button>
            <label className="btn btn-ghost cursor-pointer">
              <FileUp size={15} className="text-cyan-300" /> Load file
              <input
                type="file"
                className="hidden"
                accept=".txt,.md,.pdf,.docx"
                onChange={(event) => onUpload(event.target.files?.[0], false)}
              />
            </label>
            <label className="btn btn-ghost cursor-pointer">
              <ScanLine size={15} className="text-violet-300" /> Upload &amp; analyze
              <input
                type="file"
                className="hidden"
                accept=".txt,.md,.pdf,.docx"
                onChange={(event) => onUpload(event.target.files?.[0], true)}
              />
            </label>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => {
                setText(SAMPLE);
                toast.message('Sample passage loaded');
              }}
            >
              <Sparkles size={15} className="text-amber-200" /> Sample
            </button>
            <button type="button" className="btn btn-ghost" onClick={clearAll}>
              <Eraser size={15} /> Clear
            </button>
          </div>

          <p className="mt-3 text-[0.66rem] leading-relaxed text-[var(--faint)]">
            TXT, MD, PDF, and DOCX are supported. Scanned image-only PDFs require OCR, which is not enabled in this
            build.
          </p>
        </GlassCard>

        {/* ------------------------------------------------------------ verdict */}
        <GlassCard delay={0.1} glow className="relative overflow-hidden">
          {result ? (
            <div className="space-y-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="eyebrow">Analysis verdict</div>
                  <h2 className="mt-1 text-lg font-semibold text-white">{classMeta?.title}</h2>
                </div>
                <span className={clsx('chip', classMeta ? LABEL_META[classMeta.label].chip : '')}>
                  <span className={clsx('h-1.5 w-1.5 rounded-full', classMeta ? LABEL_META[classMeta.label].dot : '')} />
                  Overall
                </span>
              </div>

              <div className="flex flex-col items-center gap-6 sm:flex-row sm:items-center">
                <ScoreRing
                  value={result.ai_likelihood}
                  from={ring.from}
                  to={ring.to}
                  caption="AI-like likelihood"
                  sublabel="Overall heuristic estimate"
                  size={186}
                />
                <div className="min-w-0 flex-1 space-y-3">
                  <div className="space-y-2.5">
                    <ScoreBar label="AI-like estimate" value={result.ai_likelihood} gradient="from-rose-500 to-rose-400" />
                    <ScoreBar
                      label="More human-like"
                      value={result.human_likelihood}
                      gradient="from-emerald-500 to-emerald-400"
                    />
                  </div>
                  <div className="rounded-xl border border-[var(--border)] bg-black/20 p-3">
                    <div className="flex items-center justify-between text-[0.7rem] text-[var(--muted)]">
                      <span>Mixed / uncertain sentences</span>
                      <span className="font-semibold text-amber-200">{pct(result.mixed_likelihood, 1)}</span>
                    </div>
                    <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-white/5">
                      <motion.div
                        initial={{ width: 0 }}
                        animate={{ width: `${Math.max(0, Math.min(100, result.mixed_likelihood))}%` }}
                        transition={{ duration: 1, ease: 'easeOut' }}
                        className="h-full rounded-full bg-gradient-to-r from-amber-500 to-amber-300"
                      />
                    </div>
                    <p className="mt-1.5 text-[0.62rem] leading-snug text-[var(--faint)]">
                      Share of sentences labelled mixed — not a third probability.
                    </p>
                  </div>
                </div>
              </div>

              <p className="text-[0.8rem] leading-relaxed text-[var(--muted)]">{result.summary}</p>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <StatTile label="Words" value={result.word_count} icon={FileText} accent="violet" />
                <StatTile label="Sentences" value={result.sentence_count} icon={ScanLine} accent="cyan" />
                <StatTile label="Paragraphs" value={result.paragraph_count} icon={Braces} accent="amber" />
                <StatTile label="Signal families" value={result.signals.length} icon={Gauge} accent="rose" />
              </div>
            </div>
          ) : (
            <div className="flex min-h-[350px] flex-col items-center justify-center gap-5 px-4 text-center">
              <div className="relative flex h-20 w-20 items-center justify-center rounded-full border border-violet-400/25 bg-gradient-to-br from-violet-500/20 to-cyan-400/10 text-violet-200">
                <ScanSearch size={30} />
                <span className="absolute inset-0 rounded-full border border-violet-400/20 animate-pulse-ring" />
              </div>
              <div className="max-w-sm">
                <h2 className="text-lg font-semibold text-white">Awaiting a document</h2>
                <p className="mt-2 text-[0.8rem] leading-relaxed text-[var(--muted)]">
                  Run the analyzer to see an overall likelihood, sentence-level highlighting, paragraph roll-ups, and a
                  complete technical breakdown.
                </p>
              </div>
              <div className="grid w-full max-w-sm gap-2 text-left">
                {[
                  'Overall heuristic estimate with honest uncertainty',
                  'Sentence + paragraph labels with reasons',
                  'Surface metrics computed from your text only',
                  'PDF report built from this exact analysis',
                ].map((item) => (
                  <div key={item} className="flex items-center gap-2.5 rounded-lg border border-[var(--border)] bg-black/20 px-3 py-2">
                    <CircleCheck size={14} className="shrink-0 text-emerald-400" />
                    <span className="text-[0.74rem] text-[var(--muted)]">{item}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </GlassCard>
      </div>

      <AnimatePresence>
        {result ? (
          <motion.div
            key="analysis"
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.4 }}
            className="space-y-5"
          >
            <div className="grid gap-5 xl:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
              {/* ------------------------------------------------ highlighted text */}
              <GlassCard className="min-w-0">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-cyan-400/25 bg-cyan-400/10 text-cyan-200">
                      <Highlighter size={16} />
                    </div>
                    <div>
                      <h2 className="text-sm font-semibold text-white">Analyzed document</h2>
                      <p className="text-[0.68rem] text-[var(--faint)]">
                        Color highlighting mirrors the PDF report exactly
                      </p>
                    </div>
                  </div>
                  <span className="chip">{sentences.length} sentences</span>
                </div>

                <Legend percentages={percentages} counts={counts} compact className="mt-4" />

                <div className="mt-4 max-h-[560px] overflow-y-auto rounded-2xl border border-[var(--border)] bg-black/25 p-4 thin-scroll sm:p-5">
                  <HighlightedText
                    text={sourceText}
                    sentences={sentences}
                    selectedIndex={selected}
                    onSelect={(index) => setSelected(index)}
                  />
                </div>

                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[0.68rem] text-[var(--faint)]">
                  <span className="flex items-center gap-1.5">
                    <Info size={12} /> Click any highlighted sentence to inspect it.
                  </span>
                  <span className="tabular-nums">
                    {result.char_count.toLocaleString()} characters · {result.paragraph_count} paragraphs
                  </span>
                </div>
              </GlassCard>

              {/* --------------------------------------------------- inspector */}
              <GlassCard className="min-w-0">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <div className="eyebrow">Inspector</div>
                    <h2 className="mt-1 text-sm font-semibold text-white">
                      {selectedSentence ? `Sentence ${selectedSentence.index + 1} of ${sentences.length}` : 'Sentence detail'}
                    </h2>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => navigateSentence(-1)}
                      className="flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--border)] bg-white/[0.03] text-[var(--muted)] transition hover:text-white disabled:opacity-40"
                      disabled={!sentences.length}
                      aria-label="Previous sentence"
                    >
                      <ChevronLeft size={15} />
                    </button>
                    <button
                      type="button"
                      onClick={() => navigateSentence(1)}
                      className="flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--border)] bg-white/[0.03] text-[var(--muted)] transition hover:text-white disabled:opacity-40"
                      disabled={!sentences.length}
                      aria-label="Next sentence"
                    >
                      <ChevronRight size={15} />
                    </button>
                  </div>
                </div>

                <div className="mt-4">
                  {selectedSentence ? (
                    <div className="space-y-4">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className={clsx('chip', LABEL_META[selectedSentence.label].chip)}>
                          <span className={clsx('h-1.5 w-1.5 rounded-full', LABEL_META[selectedSentence.label].dot)} />
                          {LABEL_META[selectedSentence.label].title}
                        </span>
                        <span className="chip">Paragraph {selectedSentence.paragraph_index + 1}</span>
                        <span className="chip">{selectedSentence.word_count} words</span>
                        <span className={clsx('chip', LABEL_META[selectedSentence.label].chip)}>
                          {pct(selectedSentence.ai_likelihood, 1)} score
                        </span>
                      </div>

                      <p className="rounded-xl border border-[var(--border)] bg-black/25 p-4 text-[0.85rem] leading-relaxed text-[var(--text)]">
                        {selectedSentence.text}
                      </p>

                      <div>
                        <div className="mb-2 flex items-center justify-between text-[0.68rem] font-semibold uppercase tracking-[0.16em] text-[var(--faint)]">
                          <span>Heuristic score</span>
                          <span className="text-white">{pct(selectedSentence.ai_likelihood, 1)}</span>
                        </div>
                        <div className="h-2 overflow-hidden rounded-full bg-white/5">
                          <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: `${Math.max(2, selectedSentence.ai_likelihood)}%` }}
                            transition={{ duration: 0.7, ease: 'easeOut' }}
                            className="h-full rounded-full"
                            style={{ background: LABEL_META[selectedSentence.label].hex }}
                          />
                        </div>
                      </div>

                      <div>
                        <div className="mb-2 text-[0.68rem] font-semibold uppercase tracking-[0.16em] text-[var(--faint)]">
                          Matched signals
                        </div>
                        {selectedSentence.signals.length ? (
                          <div className="flex flex-wrap gap-1.5">
                            {selectedSentence.signals.map((signal) => (
                              <span key={signal} className="chip normal-case">
                                {signal.replace(/_/g, ' ')}
                              </span>
                            ))}
                          </div>
                        ) : (
                          <p className="text-[0.74rem] text-[var(--muted)]">
                            No tracked pattern matched this sentence.
                          </p>
                        )}
                      </div>

                      <p className="rounded-xl border border-[var(--border)] bg-[var(--panel-soft)] p-3 text-[0.74rem] leading-relaxed text-[var(--muted)]">
                        {selectedSentence.explanation}
                      </p>

                      <div className="rounded-xl border border-amber-400/20 bg-amber-500/[0.06] p-3 text-[0.68rem] leading-relaxed text-amber-100/80">
                        Sentence-level scores are independent heuristic estimates and are not additive with the overall
                        score.
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      <p className="text-[0.78rem] leading-relaxed text-[var(--muted)]">
                        Select a highlighted sentence in the document, or jump to one of the highest-scoring sentences
                        below.
                      </p>
                      <div className="space-y-2">
                        {topSentences.map((sentence) => {
                          const meta = LABEL_META[sentence.label];
                          return (
                            <button
                              key={sentence.index}
                              type="button"
                              onClick={() => selectFromList(sentence.index)}
                              className="w-full rounded-xl border border-[var(--border)] bg-[var(--panel-soft)] p-3 text-left transition hover:border-[var(--border-strong)] hover:bg-white/[0.05]"
                            >
                              <div className="flex items-center justify-between gap-2 text-[0.68rem]">
                                <span className="text-[var(--muted)]">Sentence {sentence.index + 1}</span>
                                <span className={clsx('font-semibold', meta.text)}>{pct(sentence.ai_likelihood, 1)}</span>
                              </div>
                              <p className="mt-1 line-clamp-2 text-[0.76rem] leading-relaxed text-[var(--text)]">
                                {sentence.text}
                              </p>
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}
                </div>
              </GlassCard>
            </div>

            {/* ------------------------------------------------------- tabbed analysis */}
            <GlassCard padded={false} className="overflow-hidden">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border)] px-4 pt-4 sm:px-6">
                <div className="flex flex-wrap items-center gap-1">
                  {[
                    { key: 'sentences' as TabKey, label: 'Sentences', icon: ScanLine, count: sentences.length },
                    { key: 'paragraphs' as TabKey, label: 'Paragraphs', icon: Braces, count: paragraphs.length },
                    { key: 'signals' as TabKey, label: 'Signals', icon: Gauge, count: result.signals.length },
                    { key: 'technical' as TabKey, label: 'Technical', icon: ChartColumn, count: null },
                  ].map(({ key, label, icon: Icon, count }) => {
                    const active = tab === key;
                    return (
                      <button
                        key={key}
                        type="button"
                        onClick={() => setTab(key)}
                        className={clsx(
                          'relative flex items-center gap-2 rounded-lg px-3 py-2 text-[0.78rem] font-medium transition',
                          active ? 'text-white' : 'text-[var(--muted)] hover:text-white',
                        )}
                      >
                        {active ? (
                          <motion.span
                            layoutId="detector-tab"
                            className="absolute inset-0 rounded-lg border border-violet-400/30 bg-gradient-to-r from-violet-500/20 to-cyan-400/10"
                            transition={{ type: 'spring', stiffness: 420, damping: 34 }}
                          />
                        ) : null}
                        <Icon size={14} className="relative" />
                        <span className="relative">{label}</span>
                        {count !== null ? (
                          <span className="relative rounded-md bg-white/10 px-1.5 py-0.5 text-[0.62rem] tabular-nums text-white/80">
                            {count}
                          </span>
                        ) : null}
                      </button>
                    );
                  })}
                </div>
                <span className="hidden pb-2 text-[0.66rem] text-[var(--faint)] sm:block">
                  Same data as the PDF report
                </span>
              </div>

              <div className="p-4 sm:p-6">
                <AnimatePresence mode="wait">
                  <motion.div
                    key={tab}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -6 }}
                    transition={{ duration: 0.2 }}
                  >
                    {tab === 'sentences' ? (
                      <div className="space-y-4">
                        <div className="flex flex-wrap items-center justify-between gap-3">
                          <div className="flex flex-wrap gap-1.5">
                            <FilterChip
                              active={filter === 'all'}
                              onClick={() => setFilter('all')}
                              label="All"
                              count={sentences.length}
                            />
                            {LABEL_ORDER.map((label) => (
                              <FilterChip
                                key={label}
                                active={filter === label}
                                onClick={() => setFilter(label)}
                                label={LABEL_META[label].short}
                                count={counts[label] ?? 0}
                                accent={LABEL_META[label].chip}
                              />
                            ))}
                          </div>
                          <span className="text-[0.68rem] text-[var(--faint)]">
                            {filteredSentences.length} shown · ordered by document position
                          </span>
                        </div>

                        <div className="grid gap-2.5 lg:grid-cols-2">
                          {filteredSentences.map((sentence, index) => (
                            <SentenceCard
                              key={sentence.index}
                              sentence={sentence}
                              position={sentences.findIndex((item) => item.index === sentence.index) + 1 || index + 1}
                              selected={selected === sentence.index}
                              onSelect={() => selectFromList(sentence.index)}
                            />
                          ))}
                        </div>
                        {!filteredSentences.length ? (
                          <p className="rounded-xl border border-[var(--border)] bg-[var(--panel-soft)] p-6 text-center text-sm text-[var(--muted)]">
                            No sentences match this filter.
                          </p>
                        ) : null}
                      </div>
                    ) : null}

                    {tab === 'paragraphs' ? (
                      <div className="space-y-2.5">
                        {paragraphs.map((paragraph) => (
                          <ParagraphCard
                            key={paragraph.index}
                            paragraph={paragraph}
                            position={paragraph.index + 1}
                            selected={selectedSentence?.paragraph_index === paragraph.index}
                            onSelect={() => {
                              const first = sentences.find((sentence) => sentence.paragraph_index === paragraph.index);
                              if (first) selectFromList(first.index);
                            }}
                          />
                        ))}
                        {!paragraphs.length ? (
                          <p className="rounded-xl border border-[var(--border)] bg-[var(--panel-soft)] p-6 text-center text-sm text-[var(--muted)]">
                            No paragraph-level analysis was returned.
                          </p>
                        ) : null}
                      </div>
                    ) : null}

                    {tab === 'signals' ? (
                      <SignalBreakdown
                        signals={result.signals}
                        suggestions={result.suggestions}
                        highlighted={result.highlighted_segments}
                      />
                    ) : null}

                    {tab === 'technical' ? <TechnicalAnalysis technical={result.technical_analysis} /> : null}
                  </motion.div>
                </AnimatePresence>
              </div>
            </GlassCard>

            {/* --------------------------------------------------- methodology */}
            <div className="grid gap-5 lg:grid-cols-2">
              <GlassCard>
                <div className="mb-3 flex items-center gap-2.5">
                  <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-violet-400/25 bg-violet-500/10 text-violet-200">
                    <Info size={16} />
                  </div>
                  <h2 className="text-sm font-semibold text-white">How this analysis works</h2>
                </div>
                <p className="text-[0.78rem] leading-relaxed text-[var(--muted)]">
                  The analyzer applies a fixed dictionary of ten regex-based AI-tell families: chatbot residue,
                  significance inflation, AI-favoured vocabulary, staged openers, “not X but Y” contrasts,
                  rule-of-three listing, vague attribution, filler transitions, passive-voice hints, and em-dash usage.
                </p>
                <p className="mt-2 text-[0.78rem] leading-relaxed text-[var(--muted)]">
                  Overall AI-likelihood combines signal density per 100 words with weight bonuses for the strongest
                  families. Sentences are scored independently with fixed thresholds (65+ strong, 35+ mixed, 15+ weak,
                  otherwise human-like). Paragraph scores are word-weighted averages of their sentences. Technical
                  metrics are computed directly from the submitted text.
                </p>
                <div className="mt-3 rounded-xl border border-[var(--border)] bg-black/20 p-3 text-[0.72rem] leading-relaxed text-[var(--faint)]">
                  {result.confidence_note}
                </div>
              </GlassCard>

              <GlassCard>
                <div className="mb-3 flex items-center gap-2.5">
                  <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-amber-400/25 bg-amber-500/10 text-amber-200">
                    <ShieldCheck size={16} />
                  </div>
                  <h2 className="text-sm font-semibold text-white">Limitations &amp; responsible use</h2>
                </div>
                <ul className="space-y-2">
                  {result.limitations.map((limitation, index) => (
                    <li
                      key={index}
                      className="flex items-start gap-2.5 rounded-xl border border-[var(--border)] bg-[var(--panel-soft)] p-2.5 text-[0.74rem] leading-relaxed text-[var(--muted)]"
                    >
                      <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-amber-300/80" />
                      {limitation}
                    </li>
                  ))}
                </ul>
              </GlassCard>
            </div>

            <div className="flex flex-col items-center justify-between gap-3 rounded-2xl border border-[var(--border)] bg-black/20 px-4 py-4 sm:flex-row">
              <p className="text-[0.72rem] text-[var(--faint)]">
                Report ID <span className="font-mono text-[var(--muted)]">{reportId || '—'}</span> · generated from this
                exact analysis
              </p>
              <button type="button" className="btn btn-primary" onClick={downloadReport} disabled={reportLoading}>
                {reportLoading ? <LoaderCircle size={16} className="animate-spin" /> : <Download size={16} />}
                {reportLoading ? 'Building PDF…' : 'Download PDF report'}
              </button>
            </div>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}

function ScoreBar({ label, value, gradient }: { label: string; value: number; gradient: string }) {
  return (
    <div>
      <div className="mb-1 flex items-center justify-between text-[0.7rem] text-[var(--muted)]">
        <span>{label}</span>
        <span className="font-semibold tabular-nums text-white">{pct(value, 1)}</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-white/5">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${Math.max(0, Math.min(100, value))}%` }}
          transition={{ duration: 1, ease: 'easeOut' }}
          className={clsx('h-full rounded-full bg-gradient-to-r', gradient)}
        />
      </div>
    </div>
  );
}

function FilterChip({
  active,
  onClick,
  label,
  count,
  accent,
}: {
  active: boolean;
  onClick: () => void;
  label: string;
  count: number;
  accent?: string;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={clsx(
        'rounded-lg border px-2.5 py-1 text-[0.7rem] font-medium transition',
        active
          ? accent || 'border-violet-400/40 bg-violet-500/15 text-white'
          : 'border-[var(--border)] bg-black/20 text-[var(--muted)] hover:border-[var(--border-strong)] hover:text-white',
        active && accent && 'ring-1 ring-white/20',
      )}
    >
      {label} <span className="tabular-nums opacity-70">{count}</span>
    </button>
  );
}
