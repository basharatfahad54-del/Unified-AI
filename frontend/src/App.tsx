import { Navigate, Route, Routes } from 'react-router-dom';
import Layout from '@/components/Layout';
import Humanizer from '@/pages/Humanizer';
import Detector from '@/pages/Detector';
import HistoryPage from '@/pages/History';
import SettingsPage from '@/pages/Settings';
import BatchPage from '@/pages/Batch';

export default function App() {
  return (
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
  );
}
