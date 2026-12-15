export type ThemePreference = 'light' | 'dark' | 'system';
export type PreferredMode = 'auto' | 'standard';

export interface UserPreferences {
  theme: ThemePreference;
  defaultStyle: 'academic' | 'professional' | 'casual' | 'conversational' | 'technical' | 'neutral';
  defaultIntensity: number;
  defaultMode: PreferredMode;
}

export const DEFAULT_PREFERENCES: UserPreferences = {
  theme: 'dark',
  defaultStyle: 'professional',
  defaultIntensity: 70,
  defaultMode: 'auto',
};

const STORAGE_KEY = 'uah.preferences';

export function loadPreferences(): UserPreferences {
  if (typeof window === 'undefined') return DEFAULT_PREFERENCES;
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_PREFERENCES;
    const parsed = JSON.parse(raw) as Partial<UserPreferences>;
    return {
      theme: isTheme(parsed.theme) ? parsed.theme : DEFAULT_PREFERENCES.theme,
      defaultStyle: isStyle(parsed.defaultStyle) ? parsed.defaultStyle : DEFAULT_PREFERENCES.defaultStyle,
      defaultIntensity: isIntensity(parsed.defaultIntensity) ? parsed.defaultIntensity : DEFAULT_PREFERENCES.defaultIntensity,
      defaultMode: isMode(parsed.defaultMode) ? parsed.defaultMode : DEFAULT_PREFERENCES.defaultMode,
    };
  } catch {
    return DEFAULT_PREFERENCES;
  }
}

export function savePreferences(prefs: UserPreferences): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
}

export function updatePreferences(patch: Partial<UserPreferences>): UserPreferences {
  const next = { ...loadPreferences(), ...patch };
  savePreferences(next);
  return next;
}

export function resolveMode(mode: PreferredMode): 'hybrid' | 'rule' {
  return mode === 'standard' ? 'rule' : 'hybrid';
}

function isTheme(value: unknown): value is ThemePreference {
  return value === 'light' || value === 'dark' || value === 'system';
}

function isStyle(value: unknown): value is UserPreferences['defaultStyle'] {
  return ['academic', 'professional', 'casual', 'conversational', 'technical', 'neutral'].includes(String(value));
}

function isIntensity(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value) && value >= 10 && value <= 100;
}

function isMode(value: unknown): value is PreferredMode {
  return value === 'auto' || value === 'standard';
}

export function applyTheme(theme: ThemePreference): void {
  if (typeof document === 'undefined') return;
  const root = document.documentElement;
  const resolved = theme === 'system'
    ? (window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark')
    : theme;
  root.dataset.theme = resolved;
  root.style.colorScheme = resolved;
}
