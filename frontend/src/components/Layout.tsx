import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  Clock,
  Layers,
  Menu,
  Origami,
  ScanSearch,
  Settings,
  WandSparkles,
  X,
} from 'lucide-react';
import clsx from 'clsx';
import { getHealth } from '@/lib/api';

const primary = [
  { to: '/humanizer', label: 'Humanizer', icon: WandSparkles, hint: 'Rewrite text' },
  { to: '/detector', label: 'AI Detector', icon: ScanSearch, hint: 'Analyze writing' },
];

const tools = [
  { to: '/batch', label: 'Batch', icon: Layers },
  { to: '/history', label: 'History', icon: Clock },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export default function Layout() {
  const [open, setOpen] = useState(false);
  const [status, setStatus] = useState<'checking' | 'online' | 'offline'>('checking');
  const location = useLocation();

  useEffect(() => {
    setOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    let active = true;
    getHealth()
      .then(() => active && setStatus('online'))
      .catch(() => active && setStatus('offline'));
    return () => {
      active = false;
    };
  }, [location.pathname]);

  return (
    <div className="relative flex min-h-screen flex-col">
      <div className="app-backdrop" aria-hidden="true">
        <div className="app-grid" />
        <div className="aurora aurora-a" />
        <div className="aurora aurora-b" />
        <div className="aurora aurora-c" />
        <div className="app-noise" />
      </div>

      <header className="sticky top-0 z-40">
        <div className="mx-auto w-full max-w-7xl px-3 pt-3 sm:px-6">
          <div className="glass flex h-16 items-center justify-between gap-3 rounded-2xl px-3 sm:px-4">
            <Link to="/humanizer" className="group flex items-center gap-3">
              <div className="relative flex h-10 w-10 items-center justify-center rounded-xl border border-white/15 bg-gradient-to-br from-violet-500/80 via-indigo-500/70 to-cyan-400/60 text-white shadow-[0_0_34px_-10px_rgba(139,92,246,1)]">
                <Origami size={20} />
                <span className="absolute inset-0 rounded-xl ring-1 ring-inset ring-white/20" />
              </div>
              <div className="leading-tight">
                <div className="text-[0.82rem] font-semibold tracking-[0.14em] text-white">UNIFIED AI</div>
                <div className="text-[0.6rem] font-medium uppercase tracking-[0.28em] text-[var(--faint)]">
                  Writing Studio
                </div>
              </div>
            </Link>

            <nav className="hidden items-center gap-1 rounded-xl border border-[var(--border)] bg-black/25 p-1 md:flex">
              {primary.map(({ to, label, icon: Icon }) => (
                <NavLink key={to} to={to} className="relative">
                  {({ isActive }) => (
                    <span
                      className={clsx(
                        'relative flex items-center gap-2 rounded-lg px-3.5 py-2 text-[0.82rem] font-medium transition',
                        isActive ? 'text-white' : 'text-[var(--muted)] hover:text-white',
                      )}
                    >
                      {isActive ? (
                        <motion.span
                          layoutId="primary-nav-pill"
                          className="absolute inset-0 rounded-lg border border-violet-400/30 bg-gradient-to-r from-violet-500/25 to-cyan-400/15 shadow-[0_0_28px_-12px_rgba(139,92,246,1)]"
                          transition={{ type: 'spring', stiffness: 420, damping: 34 }}
                        />
                      ) : null}
                      <Icon size={15} className="relative" />
                      <span className="relative">{label}</span>
                    </span>
                  )}
                </NavLink>
              ))}
            </nav>

            <div className="flex items-center gap-1.5">
              <div
                className="hidden items-center gap-2 rounded-full border border-[var(--border)] bg-black/25 px-3 py-1.5 text-[0.68rem] font-medium text-[var(--muted)] sm:flex"
                title={status === 'online' ? 'Backend reachable' : status === 'offline' ? 'Backend not reachable — open Settings' : 'Checking backend'}
              >
                <span className="relative flex h-2 w-2">
                  <span
                    className={clsx(
                      'absolute inline-flex h-full w-full rounded-full opacity-60',
                      status === 'online' && 'animate-ping bg-emerald-400',
                    )}
                  />
                  <span
                    className={clsx(
                      'relative inline-flex h-2 w-2 rounded-full',
                      status === 'online' && 'bg-emerald-400',
                      status === 'offline' && 'bg-rose-400',
                      status === 'checking' && 'bg-amber-300',
                    )}
                  />
                </span>
                {status === 'online' ? 'API ready' : status === 'offline' ? 'API offline' : 'Connecting'}
              </div>

              <div className="hidden items-center gap-1 sm:flex">
                {tools.map(({ to, label, icon: Icon }) => (
                  <NavLink
                    key={to}
                    to={to}
                    title={label}
                    className={({ isActive }) =>
                      clsx(
                        'flex h-9 w-9 items-center justify-center rounded-lg border border-transparent text-[var(--muted)] transition hover:border-[var(--border)] hover:bg-white/[0.05] hover:text-white',
                        isActive && 'border-[var(--border)] bg-white/[0.06] text-violet-200',
                      )
                    }
                  >
                    <Icon size={16} />
                  </NavLink>
                ))}
              </div>

              <div className="mx-1 hidden h-6 w-px bg-white/10 sm:block" />

              <button
                type="button"
                className="flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--border)] bg-white/[0.04] text-white md:hidden"
                onClick={() => setOpen((value) => !value)}
                aria-label="Toggle navigation"
                aria-expanded={open}
              >
                {open ? <X size={17} /> : <Menu size={17} />}
              </button>
            </div>
          </div>

          <AnimatePresence>
            {open ? (
              <motion.div
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.2 }}
                className="glass mt-2 overflow-hidden rounded-2xl p-2 md:hidden"
              >
                <div className="grid gap-1">
                  {[...primary, ...tools].map(({ to, label, icon: Icon }) => (
                    <NavLink
                      key={to}
                      to={to}
                      className={({ isActive }) =>
                        clsx(
                          'flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition',
                          isActive
                            ? 'bg-gradient-to-r from-violet-500/25 to-cyan-400/10 text-white'
                            : 'text-[var(--muted)] hover:bg-white/[0.05] hover:text-white',
                        )
                      }
                    >
                      <Icon size={16} />
                      {label}
                    </NavLink>
                  ))}
                </div>
              </motion.div>
            ) : null}
          </AnimatePresence>
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-3 pb-14 pt-7 sm:px-6 sm:pt-9">
        <Outlet />
      </main>

      <footer className="mx-auto w-full max-w-7xl px-3 pb-8 sm:px-6">
        <div className="flex flex-col items-center justify-between gap-3 border-t border-[var(--border)] pt-5 text-[0.7rem] text-[var(--faint)] sm:flex-row">
          <span>Unified AI Humanizer · local-first writing analysis studio</span>
          <span className="flex items-center gap-2">
            <span className="h-1 w-1 rounded-full bg-violet-400/70" />
            Heuristic indicators, not authorship proof
          </span>
        </div>
      </footer>
    </div>
  );
}
