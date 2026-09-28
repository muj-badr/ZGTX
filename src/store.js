const STORAGE_KEY = 'forge.zgtx.v0.1';

export const VISION_CATEGORIES = [
  'vision',
  'strategic_direction',
  'current_bet',
  'target_sector',
  'capability',
  'rejected_direction',
  'strategy_change',
];

const DEFAULT_STATE = {
  company: {
    summary: '',
    priorities: [],
    updated_at: null,
  },
  projects: [],
  opportunities: [],
  vision: [],
};

function cloneDefault() {
  return JSON.parse(JSON.stringify(DEFAULT_STATE));
}

export function loadState() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return cloneDefault();
    const parsed = JSON.parse(raw);
    return {
      company: {
        summary: String(parsed?.company?.summary || ''),
        priorities: Array.isArray(parsed?.company?.priorities)
          ? parsed.company.priorities.map(String)
          : [],
        updated_at: parsed?.company?.updated_at || null,
      },
      projects: Array.isArray(parsed?.projects) ? parsed.projects : [],
      opportunities: Array.isArray(parsed?.opportunities)
        ? parsed.opportunities.filter(item => item?.company_only !== false)
        : [],
      vision: Array.isArray(parsed?.vision) ? parsed.vision : [],
    };
  } catch {
    return cloneDefault();
  }
}

export function saveState(state) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
}

export function newId(prefix) {
  const rand = crypto?.randomUUID?.() || Math.random().toString(36).slice(2);
  return `${prefix}-${rand}`;
}

export function nowIso() {
  return new Date().toISOString();
}
