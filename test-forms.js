// End-to-end check of form delivery against a stand-in for the Resend API.
// Run: node test-forms.js   (no network, no real key)
const http = require('node:http');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const assert = require('node:assert/strict');

const received = [];
let failNext = 0;
const stub = http.createServer((req, res) => {
  let b = '';
  req.on('data', (c) => (b += c));
  req.on('end', () => {
    if (failNext > 0) { failNext--; res.writeHead(503); return res.end(); }
    received.push({ auth: req.headers.authorization, body: JSON.parse(b) });
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end('{"id":"stub"}');
  });
});

const wait = (ms) => new Promise((r) => setTimeout(r, ms));
async function until(fn, ms = 8000) {
  const end = Date.now() + ms;
  while (Date.now() < end) { if (fn()) return; await wait(50); }
  throw new Error('timed out');
}

async function main() {
  await new Promise((r) => stub.listen(0, r));
  const dataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'gig-forms-'));
  const port = 8190 + Math.floor(Math.random() * 500);
  const srv = spawn(process.execPath, [path.join(__dirname, 'server.js')], {
    env: { ...process.env, PORT: String(port), DATA_DIR: dataDir, STAGING: '1', RESEND_API_KEY: 'test_key',
      MAIL_FROM: 'GIG Website <web@example.test>', MAIL_TO: 'hello@gig.live', RESEND_URL: `http://127.0.0.1:${stub.address().port}/emails` },
    stdio: ['ignore', 'pipe', 'inherit'],
  });
  let log = '';
  srv.stdout.on('data', (d) => (log += d));
  await until(() => log.includes('gig-site on'));
  const post = (data) => fetch(`http://127.0.0.1:${port}/api/enquiry`, {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(data),
  });

  try {
    // 1. Contact form: stored, emailed as plain text, reply-to = visitor.
    let r = await post({ kind: 'contact', name: 'Ada <b>Test</b>', email: 'ada@example.com', message: 'Hello\r\nBcc: evil@x.com', consent: true });
    assert.equal(r.status, 200);
    await until(() => received.length === 1);
    const m = received[0];
    assert.equal(m.auth, 'Bearer test_key');
    assert.deepEqual(m.body.to, ['hello@gig.live']);
    assert.equal(m.body.reply_to, 'ada@example.com');
    assert.equal(m.body.subject, '[STAGING] Contact form: Ada <b>Test</b>');
    assert.ok(!('html' in m.body), 'never sends HTML');
    assert.ok(!/[\r\n]/.test(m.body.subject), 'no header injection via subject');
    assert.ok(m.body.text.includes('Hello  Bcc: evil@x.com'), 'line breaks in input are flattened');
    assert.ok(m.body.text.includes('Privacy consent given: yes'));

    // 2. Join form and newsletter.
    await post({ kind: 'join', name: 'Sam', email: 'sam@example.com', message: 'I want in', consent: true });
    await post({ kind: 'newsletter', email: 'news@example.com' });
    await until(() => received.length === 3);
    assert.equal(received[1].body.subject, '[STAGING] Becoming a GIG person form: Sam');
    assert.equal(received[2].body.subject, '[STAGING] Newsletter sign-up');

    // 3. Resend down twice: retried, still delivered, and stored before mailing.
    failNext = 2;
    await post({ kind: 'contact', name: 'Retry', email: 'retry@example.com', message: 'x', consent: true });
    await until(() => received.length === 4, 10000);
    assert.equal(received[3].body.reply_to, 'retry@example.com');

    // 4. Rejected input and honeypot never send mail.
    assert.equal((await post({ kind: 'contact', name: 'x', email: 'bad', message: 'x', consent: true })).status, 400);
    assert.equal((await post({ kind: 'contact', name: 'x', email: 'a@b.co', message: 'x', consent: false })).status, 400);
    assert.equal((await post({ kind: 'contact', name: 'bot', email: 'a@b.co', message: 'x', consent: true, website: 'spam' })).status, 200);
    await wait(400);
    assert.equal(received.length, 4);

    const rows = fs.readFileSync(path.join(dataDir, 'enquiries.jsonl'), 'utf8').trim().split('\n');
    assert.equal(rows.length, 4, 'every valid submission stored');
    assert.ok(!/ada@example.com/.test(log), 'logs carry no personal data');
    console.log('PASS: 4 emails delivered, retries work, bad input and bots send nothing, logs clean');
  } finally {
    srv.kill();
    stub.close();
    fs.rmSync(dataDir, { recursive: true, force: true });
  }
}

main().catch((e) => { console.error('FAIL', e); process.exit(1); });
