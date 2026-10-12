export const LEGACY_STORAGE_KEY = 'forge.zgtx.v0.1';
export const MIGRATION_KEY = 'forge.zgtx.v0.2.migrated';

const EMPTY_LEGACY = {company: {summary: '', priorities: [], updated_at: null}, projects: [], opportunities: [], vision: []};

export function readLegacyState(storage = globalThis.localStorage) {
  try {
    const parsed = JSON.parse(storage?.getItem(LEGACY_STORAGE_KEY) || 'null');
    if (!parsed) return structuredClone(EMPTY_LEGACY);
    return {
      company: {
        summary: String(parsed?.company?.summary || ''),
        priorities: Array.isArray(parsed?.company?.priorities) ? parsed.company.priorities.map(String) : [],
        updated_at: parsed?.company?.updated_at || null,
      },
      projects: Array.isArray(parsed?.projects) ? parsed.projects : [],
      opportunities: Array.isArray(parsed?.opportunities) ? parsed.opportunities.filter(item => item?.company_only !== false) : [],
      vision: Array.isArray(parsed?.vision) ? parsed.vision : [],
    };
  } catch {
    return structuredClone(EMPTY_LEGACY);
  }
}

export function legacyMigrationRecords(storage = globalThis.localStorage) {
  const legacy = readLegacyState(storage);
  const records = [];
  for (const project of legacy.projects) {
    records.push({
      id: project.id || newId('legacy-project'),
      type: 'mission',
      title: project.title || 'Migrated project',
      data: {
        status: project.status || 'active',
        priority: project.priority || 'medium',
        next_action: project.note || '',
        origin: 'v0.1 project',
      },
    });
  }
  for (const opportunity of legacy.opportunities) {
    const fundingTypes = new Set(['grant', 'program']);
    records.push({
      id: opportunity.id || newId('legacy-opportunity'),
      type: fundingTypes.has(opportunity.type) ? 'funding' : 'lead',
      title: opportunity.title || 'Migrated opportunity',
      data: {...opportunity, origin: 'v0.1 opportunity'},
    });
  }
  for (const item of legacy.vision) {
    records.push({
      id: item.id || newId('legacy-vision'),
      type: 'note',
      title: item.title || 'Migrated strategy note',
      data: {content: item.body || '', category: item.category || 'strategy', origin: 'v0.1 vision'},
    });
  }
  if (legacy.company.summary || legacy.company.priorities.length) {
    records.push({
      id: 'legacy-company-state',
      type: 'setting',
      title: 'Migrated company state',
      data: {...legacy.company, origin: 'v0.1 company state'},
    });
  }
  return records;
}

export function migrationComplete(storage = globalThis.localStorage) {
  return storage?.getItem(MIGRATION_KEY) === 'true';
}

export function markMigrationComplete(storage = globalThis.localStorage) {
  storage?.setItem(MIGRATION_KEY, 'true');
}

export function newId(prefix) {
  const rand = globalThis.crypto?.randomUUID?.() || Math.random().toString(36).slice(2);
  return `${prefix}-${rand}`;
}
