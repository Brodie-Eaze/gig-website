// Zero-dependency server for the GIG site: static files, one form endpoint,
// strict security headers, and 410 Gone for everything the old hacked
// WordPress served (spam posts, wp-*, xmlrpc) so search engines drop it.
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');

const PORT = Number(process.env.PORT) || 8080;
const PUB = path.join(__dirname, 'public');
const DATA = process.env.DATA_DIR || path.join(__dirname, 'data');
const STAGING = process.env.STAGING === '1';

// Form email. Off until RESEND_API_KEY and MAIL_FROM are set (MAIL_FROM must be on a domain verified in Resend).
const MAIL = {
  key: process.env.RESEND_API_KEY,
  from: process.env.MAIL_FROM,
  to: (process.env.MAIL_TO || 'hello@gig.live').split(',').map((s) => s.trim()).filter(Boolean),
  url: process.env.RESEND_URL || 'https://api.resend.com/emails',
};
const FORM_NAMES = { contact: 'Contact form', join: 'Becoming a GIG person form', newsletter: 'Newsletter sign-up' };

const TYPES = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.svg': 'image/svg+xml', '.webp': 'image/webp', '.ico': 'image/x-icon', '.txt': 'text/plain; charset=utf-8', '.xml': 'application/xml',
};

// Only our own script runs. Vimeo is the one allowed frame; Google Fonts the one font host.
const CSP = [
  "default-src 'self'",
  "script-src 'self'",
  "style-src 'self' https://fonts.googleapis.com",
  "font-src https://fonts.gstatic.com",
  "img-src 'self' data:",
  "frame-src https://player.vimeo.com",
  "connect-src 'self'",
  "form-action 'self'",
  "base-uri 'none'",
  "object-src 'none'",
  "frame-ancestors 'none'",
  'upgrade-insecure-requests',
].join('; ');

const SECURITY = {
  'content-security-policy': CSP,
  'x-content-type-options': 'nosniff',
  'referrer-policy': 'strict-origin-when-cross-origin',
  'permissions-policy': 'camera=(), microphone=(), geolocation=()',
  'strict-transport-security': 'max-age=31536000; includeSubDomains',
  'cross-origin-opener-policy': 'same-origin',
};

// Old URLs that still mean something.
const REDIRECTS = {
  '/homepage/': '/',
};

function send(res, status, body, headers = {}) {
  res.writeHead(status, { ...SECURITY, ...(STAGING ? { 'x-robots-tag': 'noindex, nofollow' } : {}), ...headers });
  res.end(body);
}

function servePage(res, file, status = 200) {
  fs.readFile(file, (err, buf) => {
    if (err) return send(res, 404, 'Not found', { 'content-type': TYPES['.txt'] });
    const ext = path.extname(file);
    const cache = ext === '.html' ? 'no-cache' : 'public, max-age=604800';
    send(res, status, buf, { 'content-type': TYPES[ext] || 'application/octet-stream', 'cache-control': cache });
  });
}

// ponytail: in-memory per-IP rate limit, resets on restart. Fine for one instance.
const hits = new Map();
function limited(ip) {
  const now = Date.now();
  const recent = (hits.get(ip) || []).filter((t) => now - t < 10 * 60 * 1000);
  recent.push(now);
  hits.set(ip, recent);
  return recent.length > 10;
}

const clean = (v, max) => String(v ?? '').replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, max);
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

// Plain-text email only: visitor input never becomes HTML. Retries twice on network or 5xx errors.
async function mailEnquiry(row) {
  if (!MAIL.key || !MAIL.from) return 'off';
  const lines = [
    `${FORM_NAMES[row.kind]} on ${STAGING ? 'the GIG staging site' : 'gig.live'}`,
    '',
    row.name && `Name: ${row.name}`,
    `Email: ${row.email}`,
    row.message && `\nMessage:\n${row.message}`,
    row.kind !== 'newsletter' && `\nPrivacy consent given: ${row.consent ? 'yes' : 'no'}`,
    `\nReceived: ${row.at}`,
  ].filter(Boolean);
  const body = JSON.stringify({
    from: MAIL.from,
    to: MAIL.to,
    reply_to: row.email,
    subject: `${STAGING ? '[STAGING] ' : ''}${FORM_NAMES[row.kind]}${row.name ? `: ${row.name}` : ''}`.slice(0, 200),
    text: lines.join('\n'),
  });
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      const r = await fetch(MAIL.url, {
        method: 'POST',
        headers: { authorization: `Bearer ${MAIL.key}`, 'content-type': 'application/json' },
        body,
        signal: AbortSignal.timeout(10000),
      });
      if (r.ok) return 'sent';
      if (r.status < 500) return `rejected ${r.status}`;
    } catch {
      // network error: retry
    }
    await new Promise((ok) => setTimeout(ok, attempt * 1000));
  }
  return 'failed';
}

function enquiry(req, res) {
  const ip = String(req.headers['x-forwarded-for'] || req.socket.remoteAddress || '').split(',').pop().trim();
  if (limited(ip)) return send(res, 429, '{"ok":false}', { 'content-type': 'application/json' });
  let body = '';
  req.on('data', (c) => {
    body += c;
    if (body.length > 16 * 1024) req.destroy();
  });
  req.on('end', () => {
    let d;
    try { d = JSON.parse(body); } catch { return send(res, 400, '{"ok":false}', { 'content-type': 'application/json' }); }
    // Honeypot filled: pretend success, store nothing.
    if (d.website) return send(res, 200, '{"ok":true}', { 'content-type': 'application/json' });
    const kind = ['contact', 'join', 'newsletter'].includes(d.kind) ? d.kind : null;
    const email = clean(d.email, 200);
    const row = { at: new Date().toISOString(), kind, name: clean(d.name, 120), email, message: clean(d.message, 4000), consent: d.consent === true };
    const valid = kind && EMAIL.test(email) && (kind === 'newsletter' || (row.name && row.message && row.consent));
    if (!valid) return send(res, 400, '{"ok":false}', { 'content-type': 'application/json' });
    // Sync write on the main thread, so it can never interleave with purgeOld() and lose a row.
    try {
      fs.mkdirSync(DATA, { recursive: true });
      fs.appendFileSync(ENQUIRIES, JSON.stringify(row) + '\n');
    } catch {
      return send(res, 500, '{"ok":false}', { 'content-type': 'application/json' });
    }
    // Saved first, so a mail outage never loses a submission. Mail result is logged (no personal data).
    send(res, 200, '{"ok":true}', { 'content-type': 'application/json' });
    mailEnquiry(row).then((status) => console.log(`enquiry ${kind} stored, email ${status}`));
  });
}

// Privacy: form messages are kept for 12 months, then deleted. Runs at start and daily.
const ENQUIRIES = path.join(DATA, 'enquiries.jsonl');
const KEEP_MS = Number(process.env.KEEP_DAYS || 365) * 864e5;
function purgeOld(now = Date.now()) {
  let lines;
  try { lines = fs.readFileSync(ENQUIRIES, 'utf8').split('\n').filter(Boolean); } catch { return 0; }
  const keep = lines.filter((l) => {
    try { return now - Date.parse(JSON.parse(l).at) < KEEP_MS; } catch { return true; } // never drop what we can't read
  });
  if (keep.length === lines.length) return 0;
  const tmp = ENQUIRIES + '.tmp';
  fs.writeFileSync(tmp, keep.map((l) => l + '\n').join(''));
  fs.renameSync(tmp, ENQUIRIES);
  console.log(`purged ${lines.length - keep.length} enquiries older than ${KEEP_MS / 864e5} days`);
  return lines.length - keep.length;
}
purgeOld();
setInterval(purgeOld, 864e5).unref();

const server = http.createServer((req, res) => {
  const url = new URL(req.url, 'http://x');
  let p = decodeURIComponent(url.pathname);

  if (req.method === 'POST' && p === '/api/enquiry') return enquiry(req, res);
  if (req.method !== 'GET' && req.method !== 'HEAD') return send(res, 405, 'Method not allowed');

  if (p === '/robots.txt') {
    const txt = STAGING ? 'User-agent: *\nDisallow: /\n' : 'User-agent: *\nAllow: /\nSitemap: https://www.gig.live/sitemap.xml\n';
    return send(res, 200, txt, { 'content-type': TYPES['.txt'] });
  }
  if (p === '/healthz') return send(res, 200, 'ok', { 'content-type': TYPES['.txt'] });

  if (!p.endsWith('/') && !path.extname(p)) return send(res, 301, '', { location: p + '/' + url.search });
  if (REDIRECTS[p]) return send(res, 301, '', { location: REDIRECTS[p] });
  if (p.startsWith('/people/') && p !== '/people/') return send(res, 301, '', { location: '/people/' });

  const file = path.normalize(path.join(PUB, p.endsWith('/') ? p + 'index.html' : p));
  if (!file.startsWith(PUB + path.sep)) return send(res, 400, 'Bad request');
  fs.stat(file, (err, st) => {
    if (!err && st.isFile()) return servePage(res, file);
    // Anything else is a leftover of the old site: tell crawlers it is gone for good.
    servePage(res, path.join(PUB, '404', 'index.html'), 410);
  });
});

server.listen(PORT, () => console.log(`gig-site on :${PORT}${STAGING ? ' (staging, noindex)' : ''}`));
