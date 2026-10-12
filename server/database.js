import {DatabaseSync} from 'node:sqlite';

export const RECORD_TYPES = new Set([
  'mission',
  'note',
  'reference',
  'evidence',
  'funding',
  'lead',
  'proposal',
  'dataset',
  'report',
  'setting',
]);

export function openDatabase(path = process.env.ZGTX_DB_PATH || './data/zgtx.sqlite') {
  const db = new DatabaseSync(path);
  db.exec(`
    ${path === ':memory:' ? '' : 'PRAGMA journal_mode = WAL;'}
    PRAGMA foreign_keys = ON;
    CREATE TABLE IF NOT EXISTS records (
      id TEXT PRIMARY KEY,
      owner_id TEXT NOT NULL,
      type TEXT NOT NULL,
      title TEXT NOT NULL DEFAULT '',
      data TEXT NOT NULL,
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS records_owner_type ON records(owner_id, type, updated_at DESC);
  `);
  return db;
}

export function listRecords(db, ownerId, type) {
  const rows = type
    ? db.prepare('SELECT * FROM records WHERE owner_id = ? AND type = ? ORDER BY updated_at DESC').all(ownerId, type)
    : db.prepare('SELECT * FROM records WHERE owner_id = ? ORDER BY updated_at DESC').all(ownerId);
  return rows.map(toRecord);
}

export function getRecord(db, ownerId, id) {
  const row = db.prepare('SELECT * FROM records WHERE owner_id = ? AND id = ?').get(ownerId, id);
  return row ? toRecord(row) : null;
}

export function putRecord(db, ownerId, record) {
  const now = new Date().toISOString();
  const existing = getRecord(db, ownerId, record.id);
  const normalized = {
    id: record.id,
    type: record.type,
    title: String(record.title || ''),
    data: record.data && typeof record.data === 'object' ? record.data : {},
    created_at: existing?.created_at || now,
    updated_at: now,
  };
  db.prepare(`
    INSERT INTO records(id, owner_id, type, title, data, created_at, updated_at)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(id) DO UPDATE SET
      title = excluded.title,
      data = excluded.data,
      updated_at = excluded.updated_at
    WHERE records.owner_id = excluded.owner_id AND records.type = excluded.type
  `).run(
    normalized.id,
    ownerId,
    normalized.type,
    normalized.title,
    JSON.stringify(normalized.data),
    normalized.created_at,
    normalized.updated_at,
  );
  return getRecord(db, ownerId, normalized.id);
}

export function deleteRecord(db, ownerId, id) {
  return db.prepare('DELETE FROM records WHERE owner_id = ? AND id = ?').run(ownerId, id).changes > 0;
}

function toRecord(row) {
  return {
    id: row.id,
    type: row.type,
    title: row.title,
    data: JSON.parse(row.data),
    created_at: row.created_at,
    updated_at: row.updated_at,
  };
}
