// Checks the 12-month purge of stored form messages. Run: node test-purge.js
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const assert = require('node:assert/strict');

const dataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'gig-purge-'));
const file = path.join(dataDir, 'enquiries.jsonl');
const ago = (days) => new Date(Date.now() - days * 864e5).toISOString();
fs.writeFileSync(file, [
  JSON.stringify({ at: ago(400), kind: 'contact', name: 'old' }),
  JSON.stringify({ at: ago(10), kind: 'contact', name: 'recent' }),
  'not json',
  JSON.stringify({ at: ago(366), kind: 'contact', name: 'just over' }),
  JSON.stringify({ at: ago(364), kind: 'contact', name: 'just under' }),
].join('\n') + '\n');

const port = 8700 + Math.floor(Math.random() * 200);
const srv = spawn(process.execPath, [path.join(__dirname, 'server.js')], {
  env: { ...process.env, PORT: String(port), DATA_DIR: dataDir, STAGING: '1' }, stdio: ['ignore', 'pipe', 'inherit'],
});
let log = '';
srv.stdout.on('data', (d) => (log += d));
const timer = setInterval(async () => {
  if (!log.includes('gig-site on')) return;
  clearInterval(timer);
  try {
    const left = fs.readFileSync(file, 'utf8').trim().split('\n');
    assert.deepEqual(left.map((l) => { try { return JSON.parse(l).name; } catch { return l; } }), ['recent', 'not json', 'just under']);
    assert.ok(log.includes('purged 2 enquiries'));
    // New messages still save after a purge.
    const r = await fetch(`http://127.0.0.1:${port}/api/enquiry`, { method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ kind: 'contact', name: 'New', email: 'new@example.com', message: 'hi', consent: true }) });
    assert.equal(r.status, 200);
    assert.equal(fs.readFileSync(file, 'utf8').trim().split('\n').length, 4);
    console.log('purge test passed');
  } catch (e) { console.error(e); process.exitCode = 1; }
  srv.kill();
}, 50);
