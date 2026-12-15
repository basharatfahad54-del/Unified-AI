import axios from 'axios';
import type {
  DetectionResponse,
  ExtractResponse,
  HistoryItem,
  HumanizeOptions,
  HumanizeResponse,
  ReportPayload,
} from '@/types';

export const DEFAULT_API_BASE =
  (import.meta.env.VITE_API_BASE_URL || 'https://backend-fahad-ca9f.vercel.app').replace(/\/+$/, '');

function resolveApiBase(): string {
  const raw = (localStorage.getItem('apiBaseOverride') || '').trim().replace(/\/+$/, '');
  if (raw) {
    const isLocalHost = typeof window !== 'undefined' && /^(localhost|127\.0\.0\.1)$/.test(window.location.hostname);
    const isLegacyProxy = raw === '/api' || (raw.startsWith('/') && !isLocalHost);
    const pointsToFrontend =
      typeof window !== 'undefined' && raw.startsWith('http') && raw.includes(window.location.host) && !isLocalHost;
    if (!isLegacyProxy && !pointsToFrontend) return raw;
  }
  return DEFAULT_API_BASE;
}

export const API_BASE = resolveApiBase();

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 120000,
});

export async function getConfig() {
  const { data } = await api.get('/v1/config');
  return data;
}
export async function getHealth() {
  const { data } = await api.get('/health');
  return data;
}
export async function humanizeText(text: string, options: HumanizeOptions): Promise<HumanizeResponse> {
  const { data } = await api.post('/v1/humanize', { text, options });
  return data;
}
export async function detectText(text: string, include_sentences = true): Promise<DetectionResponse> {
  const { data } = await api.post('/v1/detect', { text, include_sentences });
  return data;
}
export async function extractDocument(file: File): Promise<ExtractResponse> {
  const form = new FormData();
  form.append('file', file);
  const { data } = await api.post('/v1/documents/extract', form, { headers: { 'Content-Type': 'multipart/form-data' } });
  return data;
}
export async function detectDocument(file: File): Promise<DetectionResponse> {
  const form = new FormData();
  form.append('file', file);
  const { data } = await api.post('/v1/detect/document', form, { headers: { 'Content-Type': 'multipart/form-data' } });
  return data;
}
export async function generateReport(payload: ReportPayload): Promise<Blob> {
  const { data } = await api.post('/v1/reports/generate', payload, { responseType: 'blob' });
  return data;
}
export async function getHistory(): Promise<HistoryItem[]> {
  const { data } = await api.get('/v1/history');
  return data.items || [];
}
export async function deleteHistoryItem(id: string) {
  const { data } = await api.delete(`/v1/history/${id}`);
  return data;
}

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function downloadText(text: string, filename: string, type = 'text/plain;charset=utf-8') {
  downloadBlob(new Blob([text], { type }), filename);
}

export function errorMessage(error: unknown, fallback: string): string {
  const e = error as {
    response?: { status?: number; statusText?: string; data?: { detail?: unknown } | Blob | string };
    message?: string;
  };
  const detail = e?.response?.data;
  if (detail instanceof Blob) return fallback;
  if (typeof detail === 'string' && detail.trim()) {
    const value = detail.trim();
    if (value.startsWith('<') || value.length > 180) {
      const status = e.response?.status;
      return status ? `${fallback} (HTTP ${status})` : fallback;
    }
    return value;
  }
  const value = (detail as { detail?: unknown } | undefined)?.detail;
  if (typeof value === 'string' && value.trim()) return value;
  if (e?.message) return e.message;
  return fallback;
}
