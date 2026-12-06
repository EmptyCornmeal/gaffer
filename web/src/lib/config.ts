// User settings (entry/league IDs) + Worker API base resolution.
// Live per-user data goes through the Cloudflare proxy; the base resolves from
// (1) ?api= query param, (2) window.__GAFFER_API__, (3) localStorage, (4) none.

const LS = {
  entry: 'gaffer.entryId',
  leagues: 'gaffer.leagueIds',
  api: 'gaffer.apiBase',
  theme: 'gaffer.theme',
}

// localStorage throws in private mode / when storage is disabled. These wrappers
// degrade to "no persisted setting" instead of crashing the whole app on mount.
const safeLS = {
  get(key: string): string | null {
    try {
      return localStorage.getItem(key)
    } catch {
      return null
    }
  },
  set(key: string, val: string) {
    try {
      localStorage.setItem(key, val)
    } catch {
      /* ignore */
    }
  },
  remove(key: string) {
    try {
      localStorage.removeItem(key)
    } catch {
      /* ignore */
    }
  },
}

declare global {
  interface Window {
    __GAFFER_API__?: string
  }
}

// The proxy that's already deployed (Val Town). Baked in so live data works out
// of the box — the Settings field is only an optional override for a self-hosted
// proxy. Resolution order: ?api= → window.__GAFFER_API__ → saved override → this.
export const DEFAULT_API_BASE = 'https://gaffer-proxy.val.run/api'

export function apiBase(): string | null {
  try {
    const q = new URLSearchParams(location.search).get('api')
    if (q) safeLS.set(LS.api, q)
  } catch {
    /* ignore */
  }
  if (typeof window !== 'undefined' && window.__GAFFER_API__) return window.__GAFFER_API__
  return safeLS.get(LS.api) || DEFAULT_API_BASE
}

export function setApiBase(v: string) {
  safeLS.set(LS.api, v.replace(/\/$/, ''))
}

/** The user's explicitly-saved override, or null when running on the default. */
export function getApiOverride(): string | null {
  return safeLS.get(LS.api)
}

/** Extract a numeric id from a raw value or a pasted FPL URL. */
export function parseId(raw: string): number | null {
  const m = raw.match(/\d{2,}/)
  return m ? Number(m[0]) : null
}

// No default entry or league. The site is public, so it ships linked to nobody:
// a visitor links their own team from the Settings sidebar (saved to
// localStorage). Until then the manager pages show their empty states, and the
// browser fetches no one's picks. Empty-string overrides are respected as
// "cleared".
export const DEFAULT_ENTRY_ID: number | null = null
export const DEFAULT_LEAGUE_IDS: number[] = []

export function getEntryId(): number | null {
  const v = safeLS.get(LS.entry)
  if (v !== null) return v ? Number(v) : null
  return DEFAULT_ENTRY_ID
}
export function setEntryId(v: number | null) {
  if (v) safeLS.set(LS.entry, String(v))
  else safeLS.set(LS.entry, '') // explicit clear — beats the default
}

export function getLeagueIds(): number[] {
  const v = safeLS.get(LS.leagues)
  if (v !== null) return v.split(',').map(Number).filter(Boolean)
  return DEFAULT_LEAGUE_IDS
}
export function setLeagueIds(ids: number[]) {
  safeLS.set(LS.leagues, ids.join(','))
}

export function getTheme(): 'dark' | 'light' {
  return (safeLS.get(LS.theme) as 'dark' | 'light') || 'dark'
}
export function setTheme(t: 'dark' | 'light') {
  safeLS.set(LS.theme, t)
  document.documentElement.setAttribute('data-theme', t)
  // keep the mobile browser-chrome colour in sync with the theme
  try {
    const m = document.querySelector('meta[name="theme-color"]')
    if (m) m.setAttribute('content', t === 'light' ? '#eef2f7' : '#080e1a')
  } catch {
    /* ignore */
  }
}
