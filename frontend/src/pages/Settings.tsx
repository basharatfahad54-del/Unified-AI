import { useEffect, useState } from 'react';
import { CircleCheck, RefreshCw, Server, Settings, ShieldCheck, TriangleAlert } from 'lucide-react';
import { toast } from 'sonner';
import { API_BASE, DEFAULT_API_BASE, errorMessage, getConfig, getHealth } from '@/lib/api';
import PageHeader, { Pill } from '@/components/ui/PageHeader';
import GlassCard from '@/components/ui/GlassCard';

export default function SettingsPage() {
  const [health, setHealth] = useState<any>(null);
  const [config, setConfig] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [apiBase, setApiBase] = useState(localStorage.getItem('apiBaseOverride') || API_BASE);

  async function load() {
    setLoading(true);
    try {
      const [healthResponse, configResponse] = await Promise.all([getHealth(), getConfig()]);
      setHealth(healthResponse);
      setConfig(configResponse);
    } catch (error) {
      toast.error(errorMessage(error, 'Failed to reach the backend'));
      setHealth(null);
      setConfig(null);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  function saveApiBase() {
    const next = apiBase.trim().replace(/\/+$/, '');
    if (!next || next === DEFAULT_API_BASE) {
      localStorage.removeItem('apiBaseOverride');
      setApiBase(DEFAULT_API_BASE);
      toast.success('Using the default API base. Reload the page to apply.');
      return;
    }
    localStorage.setItem('apiBaseOverride', next);
    setApiBase(next);
    toast.success('Saved. Reload the page to apply the API base override.');
  }

  function resetApiBase() {
    localStorage.removeItem('apiBaseOverride');
    setApiBase(DEFAULT_API_BASE);
    toast.success('API base reset to the production default. Reload the page to apply.');
  }

  const configRows: Array<[string, unknown]> = config
    ? [
        ['App', `${config.app} v${config.version}`],
        ['Default mode', config.defaults?.mode],
        ['Default intensity', config.defaults?.intensity],
        ['Max input chars', config.defaults?.max_input_chars],
        ['Chunk size', config.defaults?.chunk_size_chars],
        ['LLM configured', config.llm_configured ? 'Yes' : 'No'],
        ['Local model configured', config.local_model_configured ? 'Yes' : 'No'],
        ['Supported modes', (config.supported_modes || []).join(', ')],
        ['Supported styles', (config.supported_styles || []).join(', ')],
      ]
    : [];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Utilities"
        title="Settings"
        description="Backend connection, runtime configuration, and operational notes for this workspace."
        icon={Settings}
        actions={
          <button type="button" className="btn btn-ghost" onClick={load} disabled={loading}>
            <RefreshCw size={15} className={loading ? 'animate-spin' : ''} /> Refresh
          </button>
        }
      >
        <div className="mt-4 flex flex-wrap gap-2">
          <Pill
            className={
              health
                ? 'border-emerald-400/25 bg-emerald-500/10 text-emerald-200'
                : 'border-amber-400/25 bg-amber-500/10 text-amber-100'
            }
          >
            {health ? <CircleCheck size={12} /> : <TriangleAlert size={12} />}
            {health ? `${health.app} v${health.version}` : 'Backend unreachable'}
          </Pill>
          <Pill>Local SQLite history</Pill>
        </div>
      </PageHeader>

      <div className="grid gap-5 lg:grid-cols-2">
        <GlassCard className="space-y-4">
          <h2 className="flex items-center gap-2.5 text-sm font-semibold text-white">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-violet-400/25 bg-violet-500/10 text-violet-200">
              <Server size={16} />
            </span>
            Backend connection
          </h2>

          <div>
            <label className="mb-1.5 block text-[0.72rem] font-medium text-[var(--muted)]">API base URL</label>
            <input value={apiBase} onChange={(event) => setApiBase(event.target.value)} className="field" />
            <p className="mt-2 text-[0.66rem] leading-relaxed text-[var(--faint)]">
              Production default is{' '}
              <code className="rounded bg-white/5 px-1 py-0.5">{DEFAULT_API_BASE}</code>. For local development use{' '}
              <code className="rounded bg-white/5 px-1 py-0.5">http://localhost:8000</code>. Stored in localStorage.
              Legacy <code className="rounded bg-white/5 px-1 py-0.5">/api</code> overrides are ignored outside localhost.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={saveApiBase} className="btn btn-primary">
              Save override
            </button>
            <button type="button" onClick={resetApiBase} className="btn btn-ghost">
              Reset default
            </button>
          </div>

          <div className="border-t border-[var(--border)] pt-4">
            <div className="mb-2 text-[0.7rem] font-semibold uppercase tracking-[0.16em] text-[var(--faint)]">Health</div>
            {health ? (
              <div className="flex items-start gap-2.5 rounded-xl border border-emerald-400/25 bg-emerald-500/10 p-3.5 text-[0.76rem] text-emerald-100">
                <CircleCheck size={17} className="mt-0.5 shrink-0 text-emerald-300" />
                <span>
                  Connected — {health.app} v{health.version} ({health.status})
                </span>
              </div>
            ) : (
              <div className="flex items-start gap-2.5 rounded-xl border border-amber-400/25 bg-amber-500/10 p-3.5 text-[0.76rem] text-amber-100">
                <TriangleAlert size={17} className="mt-0.5 shrink-0 text-amber-300" />
                <span>Backend not reachable. Check the API base URL or redeploy the backend.</span>
              </div>
            )}
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="mb-4 flex items-center gap-2.5 text-sm font-semibold text-white">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-cyan-400/25 bg-cyan-400/10 text-cyan-200">
              <Settings size={16} />
            </span>
            Backend configuration
          </h2>
          {config ? (
            <div className="space-y-0">
              {configRows.map(([key, value]) => (
                <div
                  key={key}
                  className="flex items-start justify-between gap-4 border-b border-[var(--border)] py-2.5 text-[0.78rem] last:border-0"
                >
                  <span className="text-[var(--muted)]">{key}</span>
                  <span className="break-words text-right font-medium text-[var(--text)]">{String(value ?? '—')}</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-[var(--muted)]">No configuration loaded.</p>
          )}
        </GlassCard>
      </div>

      <GlassCard>
        <h2 className="mb-3 flex items-center gap-2.5 text-sm font-semibold text-white">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-emerald-400/25 bg-emerald-500/10 text-emerald-200">
            <ShieldCheck size={16} />
          </span>
          Operational notes
        </h2>
        <ul className="grid gap-2 text-[0.78rem] leading-relaxed text-[var(--muted)] sm:grid-cols-2">
          {[
            'Rule-based humanization and heuristic detection work without external models.',
            'To enable LLM mode, set LLM_API_KEY in backend/.env.',
            'To enable local model mode, set LOCAL_MODEL_NAME and install the optional ML dependencies.',
            'AI detection scores are heuristic indicators, not proof of AI or human authorship.',
            'PDF extraction works for text-based PDFs. Scanned image-only PDFs require OCR, which is not enabled in this build.',
            'Reports are generated from the exact normalized analysis object shown in the detector.',
          ].map((note) => (
            <li key={note} className="flex items-start gap-2.5 rounded-xl border border-[var(--border)] bg-[var(--panel-soft)] p-3">
              <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-violet-300/80" />
              {note}
            </li>
          ))}
        </ul>
      </GlassCard>
    </div>
  );
}
