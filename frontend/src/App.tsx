import { useEffect, useState } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { Toaster } from 'sonner';
import Layout from '@/components/Layout';
import Humanizer from '@/pages/Humanizer';
import Detector from '@/pages/Detector';
import HistoryPage from '@/pages/History';
import SettingsPage from '@/pages/Settings';
import BatchPage from '@/pages/Batch';
import { applyTheme, loadPreferences } from '@/lib/preferences';

function resolveThemeName(): 'light' | 'dark' {
  const pref = loadPreferences().theme;
  if (pref === 'system') {
    return window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  }
  return pref;
}

export default function App() {
  const [theme, setTheme] = useState<'light' | 'dark'>(resolveThemeName);

  useEffect(() => {
    const sync = () => {
      applyTheme(loadPreferences().theme);
      setTheme(resolveThemeName());
    };
    window.addEventListener('preferences-changed', sync);
    window.addEventListener('storage', sync);
    const media = window.matchMedia('(prefers-color-scheme: light)');
    media.addEventListener('change', sync);
    return () => {
      window.removeEventListener('preferences-changed', sync);
      window.removeEventListener('storage', sync);
      media.removeEventListener('change', sync);
    };
  }, []);

  return (
    <>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Navigate to="/humanizer" replace />} />
          <Route path="/humanizer" element={<Humanizer />} />
          <Route path="/detector" element={<Detector />} />
          <Route path="/batch" element={<BatchPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/humanizer" replace />} />
        </Route>
      </Routes>
      <Toaster
        theme={theme}
        position="top-right"
        richColors
        toastOptions={{
          style: {
            background: theme === 'dark' ? 'rgba(13, 16, 33, 0.94)' : 'rgba(255,255,255,0.96)',
            border: theme === 'dark' ? '1px solid rgba(148, 163, 255, 0.18)' : '1px solid rgba(15,23,42,0.12)',
            color: theme === 'dark' ? '#e9ecff' : '#0f172a',
            backdropFilter: 'blur(16px)',
          },
        }}
      />
    </>
  );
}
