import {mkdirSync} from 'node:fs';
import {dirname} from 'node:path';

import {createZgtxServer} from './app.js';

const dbPath = process.env.ZGTX_DB_PATH || './data/zgtx.sqlite';
mkdirSync(dirname(dbPath), {recursive: true});

const port = Number(process.env.PORT || 4173);
createZgtxServer().listen(port, '127.0.0.1', () => {
  console.log(`Forge ZGTX listening on http://127.0.0.1:${port}`);
});
