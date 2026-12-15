import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle2,
  Clock3,
  Eraser,
  Info,
  Moon,
  Monitor,
  Paintbrush,
  Shield,
  SlidersHorizontal,
  Sun,
  Trash2,
} from 'lucide-react';
import { toast } from 'sonner';
import clsx from 'clsx';
import PageHeader, { Pill } from '@/components/ui/PageHeader';
import GlassCard from '@/components/ui/GlassCard';
import { clearHistory, errorMessage, getHistory } from '@/lib/api';
import {
  applyTheme,
  DEFAULT_PREFERENCES,
  loadPreferences,
  savePreferences,
  type PreferredMode,
  type ThemePreference,
  type UserPreferences,
} from '@/lib/preferences';

const STYLES: Array<{ value: UserPreferences['defaultStyle']; label: string; description: string }> = [
  { value: 'academic', label: 'Academic', description: 'Formal and structured' },
  { value: 'professional', label: 'Professional', description: 'Clear and polished' },
  { value: 'casual', label: 'Casual', description: 'Relaxed and natural' },
  { value: 'conversational', label: 'Conversational', description: 'Friendly and direct' },
  { value: 'technical', label: 'Technical', description: 'Precise and specific' },
  { value: 'neutral', label: 'Neutral', description: 'Balanced and versatile' },
];

const MODES: Array<{ value: PreferredMode; label: string; description: string; recommended?: boolean }> = [
  {
    value: 'auto',
    label: 'Automatic (Recommended)',
    description: 'Chooses the best available processing for your text.',
    recommended: true,
  },
  {
    value: 'standard',
    label: 'Standard',
    description: 'Fast, reliable rewriting that works on every document.',
  },
];

const THEMES: Array<{ value: ThemePreference; label: string; icon: typeof Sun }> = [
  { value: 'light', label: 'Light', icon: Sun },
  { value: 'dark', label: 'Dark', icon: Moon },
  { value: 'system', label: 'System', icon: Monitor },
];

export default function SettingsPage() {
  const [prefs, setPrefs] = useState<UserPreferences>(loadPreferences);
  const [saved, setSaved] = useState(false);
  const [historyCount, setHistoryCount] = useState<number | null>(null);
  const [confirmClear, setConfirmClear] = useState(false);
  const [clearing, setClearing] = useState(false);

  useEffect(() => {
    getHistory()
      .then((items) => setHistoryCount(items.length))
      .catch(() => setHistoryCount(null));
  }, []);

  function persist(next: UserPreferences) {
    setPrefs(next);
    savePreferences(next);
    applyTheme(next.theme);
    window.dispatchEvent(new Event('preferences-changed'));
    setSaved(true);
    window.setTimeout(() => setSaved(false), 1200);
  }

  function update<K extends keyof UserPreferences>(key: K, value: UserPreferences[K]) {
    persist({ ...prefs, [key]: value });
  }

  function resetDefaults() {
    persist(DEFAULT_PREFERENCES);
    toast.success('Preferences reset to defaults');
  }

  async function handleClearHistory() {
    setClearing(true);
    try {
      const res = await clearHistory();
      setHistoryCount(0);
      setConfirmClear(false);
      toast.success(res.deleted > 0 ? `Cleared ${res.deleted} history item${res.deleted === 1 ? '' : 's'}` : 'History is already clear');
    } catch (error) {
      toast.error(errorMessage(error, 'Could not clear history'));
    } finally {
      setClearing(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Preferences"
        title="Settings"
        description="Manage your preferences and personalize your writing experience."
        icon={SlidersHorizontal}
        actions={
          saved ? (
            <span className="inline-flex items-center gap-2 rounded-full border border-emerald-400/25 bg-emerald-500/10 px-3 py-1.5 text-[0.74rem] font-medium text-emerald-200">
              <CheckCircle2 size={14} /> Saved
            </span>
          ) : null
        }
      >
        <div className="mt-4 flex flex-wrap gap-2">
          <Pill className="border-violet-400/25 bg-violet-500/10 text-violet-100">Personalized</Pill>
          <Pill>Changes save automatically</Pill>
        </div>
      </PageHeader>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <GlassCard className="space-y-6">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="flex items-center gap-2.5 text-sm font-semibold text-white">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-violet-400/25 bg-violet-500/10 text-violet-200">
                  <SlidersHorizontal size={16} />
                </span>
                Humanization preferences
              </h2>
              <p className="mt-2 text-[0.78rem] leading-relaxed text-[var(--muted)]">
                Choose the defaults used when you open the Humanizer. You can still adjust any option per request.
              </p>
            </div>
            <button type="button" className="btn btn-ghost text-[0.74rem]" onClick={resetDefaults}>
              Reset defaults
            </button>
          </div>

          <div className="space-y-5">
            <div>
              <div className="mb-2 flex items-center justify-between gap-3">
                <label className="text-[0.78rem] font-medium text-[var(--text)]">Default writing style</label>
                <span className="text-[0.68rem] text-[var(--faint)]">Applied to new sessions</span>
              </div>
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {STYLES.map((style) => {
                  const active = prefs.defaultStyle === style.value;
                  return (
                    <button
                      key={style.value}
                      type="button"
                      onClick={() => update('defaultStyle', style.value)}
                      className={clsx(
                        'rounded-xl border p-3 text-left transition',
                        active
                          ? 'border-violet-400/50 bg-gradient-to-br from-violet-500/20 to-cyan-400/5 shadow-[0_0_30px_-16px_rgba(139,92,246,1)]'
                          : 'border-[var(--border)] bg-black/20 hover:border-[var(--border-strong)] hover:bg-white/[0.04]',
                      )}
                    >
                      <div className="flex items-center gap-2 text-[0.8rem] font-medium text-white">
                        <span
                          className={clsx(
                            'h-1.5 w-1.5 rounded-full',
                            active ? 'bg-violet-300 shadow-[0_0_8px_rgba(167,139,250,0.9)]' : 'bg-white/25',
                          )}
                        />
                        {style.label}
                      </div>
                      <div className="mt-1 pl-3.5 text-[0.66rem] text-[var(--faint)]">{style.description}</div>
                    </button>
                  );
                })}
              </div>
            </div>

            <div>
              <div className="mb-2 flex items-center justify-between">
                <label htmlFor="default-intensity" className="text-[0.78rem] font-medium text-[var(--text)]">
                  Default humanization intensity
                </label>
                <span className="rounded-md border border-violet-400/30 bg-violet-500/15 px-2 py-0.5 text-[0.72rem] font-semibold tabular-nums text-violet-100">
                  {prefs.defaultIntensity}
                </span>
              </div>
              <input
                id="default-intensity"
                type="range"
                min={10}
                max={100}
                step={5}
                value={prefs.defaultIntensity}
                onChange={(event) => update('defaultIntensity', Number(event.target.value))}
                className="range-neon"
              />
              <div className="mt-1.5 flex justify-between text-[0.62rem] uppercase tracking-wider text-[var(--faint)]">
                <span>Subtle</span>
                <span>Balanced</span>
                <span>Strong</span>
              </div>
            </div>

            <div>
              <div className="mb-2">
                <label className="text-[0.78rem] font-medium text-[var(--text)]">Default humanization mode</label>
                <p className="mt-1 text-[0.68rem] text-[var(--faint)]">
                  Automatic is recommended for the best balance of quality and reliability.
                </p>
              </div>
              <div className="grid gap-2 sm:grid-cols-2">
                {MODES.map((mode) => {
                  const active = prefs.defaultMode === mode.value;
                  return (
                    <button
                      key={mode.value}
                      type="button"
                      onClick={() => update('defaultMode', mode.value)}
                      className={clsx(
                        'rounded-xl border p-4 text-left transition',
                        active
                          ? 'border-violet-400/50 bg-gradient-to-br from-violet-500/20 to-cyan-400/5'
                          : 'border-[var(--border)] bg-black/20 hover:border-[var(--border-strong)]',
                      )}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-[0.82rem] font-medium text-white">{mode.label}</span>
                        {mode.recommended ? (
                          <span className="rounded-full border border-emerald-400/25 bg-emerald-500/10 px-2 py-0.5 text-[0.6rem] font-semibold text-emerald-200">
                            Recommended
                          </span>
                        ) : null}
                      </div>
                      <p className="mt-1.5 text-[0.7rem] leading-relaxed text-[var(--muted)]">{mode.description}</p>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </GlassCard>

        <div className="space-y-5">
          <GlassCard className="space-y-4">
            <h2 className="flex items-center gap-2.5 text-sm font-semibold text-white">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-cyan-400/25 bg-cyan-400/10 text-cyan-200">
                <Paintbrush size={16} />
              </span>
              Appearance
            </h2>
            <p className="text-[0.78rem] leading-relaxed text-[var(--muted)]">
              Choose how Unified AI Humanizer looks on this device.
            </p>
            <div className="grid grid-cols-3 gap-2">
              {THEMES.map(({ value, label, icon: Icon }) => {
                const active = prefs.theme === value;
                return (
                  <button
                    key={value}
                    type="button"
                    onClick={() => update('theme', value)}
                    className={clsx(
                      'flex flex-col items-center gap-2 rounded-xl border px-3 py-4 text-sm transition',
                      active
                        ? 'border-violet-400/50 bg-violet-500/15 text-white'
                        : 'border-[var(--border)] bg-black/20 text-[var(--muted)] hover:border-[var(--border-strong)] hover:text-white',
                    )}
                  >
                    <Icon size={18} className={active ? 'text-violet-300' : ''} />
                    <span className="text-[0.76rem] font-medium">{label}</span>
                  </button>
                );
              })}
            </div>
          </GlassCard>

          <GlassCard className="space-y-4">
            <h2 className="flex items-center gap-2.5 text-sm font-semibold text-white">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-emerald-400/25 bg-emerald-500/10 text-emerald-200">
                <Shield size={16} />
              </span>
              Privacy & data
            </h2>
            <p className="text-[0.78rem] leading-relaxed text-[var(--muted)]">
              Documents you upload are processed to extract text and generate results. Activity history is saved in this
              workspace so you can revisit recent work.
            </p>

            <div className="rounded-xl border border-[var(--border)] bg-[var(--panel-soft)] p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2 text-[0.8rem] font-medium text-[var(--text)]">
                    <Clock3 size={15} className="text-violet-300" />
                    Activity history
                  </div>
                  <p className="mt-1 text-[0.7rem] leading-relaxed text-[var(--faint)]">
                    {historyCount === null
                      ? 'View and manage your saved activity.'
                      : `${historyCount} saved item${historyCount === 1 ? '' : 's'} in this workspace.`}
                  </p>
                </div>
                <Link to="/history" className="btn btn-ghost text-[0.72rem]">
                  View history
                </Link>
              </div>
            </div>

            <div className="rounded-xl border border-[var(--border)] bg-[var(--panel-soft)] p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2 text-[0.8rem] font-medium text-[var(--text)]">
                    <Eraser size={15} className="text-rose-300" />
                    Clear saved history
                  </div>
                  <p className="mt-1 text-[0.7rem] leading-relaxed text-[var(--faint)]">
                    Removes saved activity records from this workspace. This does not affect documents on your device.
                  </p>
                </div>
                {!confirmClear ? (
                  <button type="button" className="btn btn-ghost text-[0.72rem]" onClick={() => setConfirmClear(true)}>
                    <Trash2 size={14} /> Clear
                  </button>
                ) : null}
              </div>

              {confirmClear ? (
                <div className="mt-3 flex flex-wrap items-center gap-2 rounded-lg border border-rose-400/20 bg-rose-500/10 p-3">
                  <span className="text-[0.72rem] text-rose-100">Clear all saved history?</span>
                  <button
                    type="button"
                    className="btn btn-ghost border-rose-400/30 text-[0.72rem] text-rose-100 hover:bg-rose-500/10"
                    onClick={handleClearHistory}
                    disabled={clearing}
                  >
                    {clearing ? 'Clearing...' : 'Yes, clear history'}
                  </button>
                  <button type="button" className="btn btn-ghost text-[0.72rem]" onClick={() => setConfirmClear(false)} disabled={clearing}>
                    Cancel
                  </button>
                </div>
              ) : null}
            </div>
          </GlassCard>

          <GlassCard className="space-y-3">
            <h2 className="flex items-center gap-2.5 text-sm font-semibold text-white">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-violet-400/25 bg-violet-500/10 text-violet-200">
                <Info size={16} />
              </span>
              About
            </h2>
            <div className="space-y-2 text-[0.78rem] leading-relaxed text-[var(--muted)]">
              <p className="font-medium text-[var(--text)]">Unified AI Humanizer</p>
              <p>
                A writing workspace for refining text, reviewing AI-writing signals, and generating clear analysis reports.
              </p>
              <p className="text-[0.7rem] text-[var(--faint)]">Version 1.0</p>
            </div>
          </GlassCard>
        </div>
      </div>
    </div>
  );
}
