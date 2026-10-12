import assert from 'node:assert/strict';
import test from 'node:test';

import {legacyMigrationRecords, markMigrationComplete, migrationComplete} from '../src/store.js';

function storage(value) {
  const map = new Map(value ? [['forge.zgtx.v0.1', JSON.stringify(value)]] : []);
  return {getItem: key => map.get(key) || null, setItem: (key, item) => map.set(key, item)};
}

test('v0.1 projects, opportunities, vision and company state are preserved as v0.2 records', () => {
  const local = storage({
    company: {summary: 'Operating', priorities: ['A']},
    projects: [{id: 'p1', title: 'Research project', note: 'Next experiment'}],
    opportunities: [{id: 'o1', title: 'Grant', type: 'grant', company_only: true}],
    vision: [{id: 'v1', title: 'Direction', body: 'Build evidence'}],
  });
  const records = legacyMigrationRecords(local);
  assert.deepEqual(records.map(item => item.type), ['mission', 'funding', 'note', 'setting']);
  assert.equal(records[0].data.origin, 'v0.1 project');
  assert.equal(local.getItem('forge.zgtx.v0.1').includes('Research project'), true, 'legacy source remains intact');
});

test('migration completion marker is separate from legacy data', () => {
  const local = storage();
  assert.equal(migrationComplete(local), false);
  markMigrationComplete(local);
  assert.equal(migrationComplete(local), true);
});
